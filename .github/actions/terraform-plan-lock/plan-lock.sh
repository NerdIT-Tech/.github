#!/usr/bin/env bash
# Plan lock for terraform-plan-lock/action.yml. All input arrives via the
# environment (OP, STATE_BUCKET, STATE_KEY, AWS_REGION, PR_NUMBER, ACTOR,
# FORCE); results go to $GITHUB_OUTPUT (status, holder, holder-actor).
set -euo pipefail

: "${OP:?op is required}"
: "${STATE_BUCKET:?state-bucket is required}"
: "${AWS_REGION:?aws-region is required}"
STATE_KEY="${STATE_KEY:-terraform.tfstate}"
PR_NUMBER="${PR_NUMBER:-}"
ACTOR="${ACTOR:-}"
FORCE="${FORCE:-false}"
LOCK_KEY="${STATE_KEY}.planlock"
OUTPUT="${GITHUB_OUTPUT:-/dev/null}"
ATTEMPTS=4

work="$(mktemp -d)"
trap 'rm -rf "${work}"' EXIT

fail() { echo "::error::terraform-plan-lock: $*" >&2; exit 1; }

# The PR number and actor end up in an S3 object other PRs read back and in
# PR comments, so accept only what a PR number and a GitHub login can be.
if [ -n "${PR_NUMBER}" ] && ! [[ "${PR_NUMBER}" =~ ^[0-9]+$ ]]; then
  fail "pr-number must be a number, got '${PR_NUMBER}'"
fi
if [ -n "${ACTOR}" ] && ! [[ "${ACTOR}" =~ ^[A-Za-z0-9][A-Za-z0-9-]*(\[bot\])?$ ]]; then
  fail "actor is not a valid GitHub login"
fi

emit() { # status holder holder-actor
  {
    echo "status=$1"
    echo "holder=${2:-}"
    echo "holder-actor=${3:-}"
  } >> "${OUTPUT}"
  echo "plan lock: $1${2:+ (held by #$2${3:+, @$3})}"
}

# Run an aws s3api call; on failure print the AWS error code to stdout via
# ERR_CODE and keep the full message in ERR_MSG. Never aborts the script, so
# callers decide which codes are expected.
ERR_CODE="" ERR_MSG=""
s3api() {
  local err="${work}/err"
  ERR_CODE="" ERR_MSG=""
  if aws s3api "$@" --region "${AWS_REGION}" >"${work}/out" 2>"${err}"; then
    return 0
  fi
  ERR_MSG="$(cat "${err}")"
  ERR_CODE="$(sed -n 's/.*An error occurred (\([A-Za-z0-9]*\)).*/\1/p' "${err}" | head -n 1)"
  return 1
}

# Read the lock. Sets EXISTS (0/1), HOLDER, HOLDER_ACTOR, ETAG. A missing key
# is "free"; any other failure (AccessDenied included) is an error and is
# never read as "free", or a permissions gap would let every PR plan.
EXISTS=0 HOLDER="" HOLDER_ACTOR="" ETAG=""
read_lock() {
  EXISTS=0 HOLDER="" HOLDER_ACTOR="" ETAG=""
  local body="${work}/lock.json"
  rm -f "${body}"
  if s3api get-object --bucket "${STATE_BUCKET}" --key "${LOCK_KEY}" "${body}"; then
    EXISTS=1
    ETAG="$(jq -r '.ETag // empty' "${work}/out")"
    HOLDER="$(jq -r '.pr // empty' "${body}" 2>/dev/null || true)"
    HOLDER_ACTOR="$(jq -r '.actor // empty' "${body}" 2>/dev/null || true)"
    [[ "${HOLDER}" =~ ^[0-9]+$ ]] || fail "lock object s3://${STATE_BUCKET}/${LOCK_KEY} is unreadable; delete it by hand"
    return 0
  fi
  case "${ERR_CODE}" in
    NoSuchKey) return 0 ;;
    *) fail "could not read s3://${STATE_BUCKET}/${LOCK_KEY} (${ERR_CODE:-unknown}): ${ERR_MSG}" ;;
  esac
}

report_existing() { # emit self|other for the lock just read
  if [ -n "${PR_NUMBER}" ] && [ "${HOLDER}" = "${PR_NUMBER}" ]; then
    emit self "${HOLDER}" "${HOLDER_ACTOR}"
  else
    emit other "${HOLDER}" "${HOLDER_ACTOR}"
  fi
}

case "${OP}" in
  check)
    [ -n "${PR_NUMBER}" ] || fail "pr-number is required for check"
    read_lock
    if [ "${EXISTS}" = 0 ]; then emit free; else report_existing; fi
    ;;

  acquire)
    [ -n "${PR_NUMBER}" ] || fail "pr-number is required for acquire"
    [ -n "${ACTOR}" ] || fail "actor is required for acquire"
    for ((i = 1; i <= ATTEMPTS; i++)); do
      read_lock
      if [ "${EXISTS}" = 1 ]; then report_existing; exit 0; fi
      jq -n --argjson pr "${PR_NUMBER}" --arg actor "${ACTOR}" \
        --arg at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
        '{pr: $pr, actor: $actor, acquired_at: $at}' > "${work}/new.json"
      # If-None-Match: * makes the write succeed only if the key is absent, so
      # two PRs racing here cannot both win.
      if s3api put-object --bucket "${STATE_BUCKET}" --key "${LOCK_KEY}" \
          --body "${work}/new.json" --content-type application/json --if-none-match '*'; then
        emit acquired "${PR_NUMBER}" "${ACTOR}"
        exit 0
      fi
      case "${ERR_CODE}" in
        PreconditionFailed | ConditionalRequestConflict) continue ;; # lost the race: re-read, report the winner
        *) fail "could not write s3://${STATE_BUCKET}/${LOCK_KEY} (${ERR_CODE:-unknown}): ${ERR_MSG}" ;;
      esac
    done
    fail "gave up taking the plan lock after ${ATTEMPTS} attempts"
    ;;

  release)
    if [ "${FORCE}" != "true" ] && [ -z "${PR_NUMBER}" ]; then
      fail "release needs pr-number, or force: true"
    fi
    for ((i = 1; i <= ATTEMPTS; i++)); do
      read_lock
      if [ "${EXISTS}" = 0 ]; then emit free; exit 0; fi
      if [ "${FORCE}" != "true" ] && [ "${HOLDER}" != "${PR_NUMBER}" ]; then
        emit other "${HOLDER}" "${HOLDER_ACTOR}" # not ours: leave it alone
        exit 0
      fi
      # If-Match on the ETag just read: if the lock changed hands since the
      # read (released and re-acquired by another PR), this fails instead of
      # deleting somebody else's fresh lock, and the loop re-evaluates.
      if s3api delete-object --bucket "${STATE_BUCKET}" --key "${LOCK_KEY}" --if-match "${ETAG}"; then
        emit released
        exit 0
      fi
      case "${ERR_CODE}" in
        PreconditionFailed | ConditionalRequestConflict) continue ;;
        NoSuchKey) emit free; exit 0 ;;
        *) fail "could not delete s3://${STATE_BUCKET}/${LOCK_KEY} (${ERR_CODE:-unknown}): ${ERR_MSG}. Conditional delete needs a current AWS CLI v2." ;;
      esac
    done
    fail "gave up releasing the plan lock after ${ATTEMPTS} attempts"
    ;;

  *) fail "op must be acquire, check or release, got '${OP}'" ;;
esac
