#!/usr/bin/env bash
# seams protected files gate: protect the main branch so nobody, agent included, can weaken
# a rule and merge it in the same step.
#
#   pull request required, 1 approval, code-owner review
#   required checks: fast-lane and merge-lane (the job names every stack's CI uses)
#   no force push, no deletion, no admin bypass
#
# Usage:
#   scripts/setup-branch-protection.sh [owner/repo] [branch]          # dry run: print the request
#   scripts/setup-branch-protection.sh [owner/repo] [branch] --apply  # send it
#
# Needs the GitHub CLI (gh) logged in as a repository admin. Run it as a human:
# agents get non-admin tokens, under their own identity (see core/reference/gates.md,
# "Protected files"): if the agent uses the human's account, code-owner review blocks
# every merge, because GitHub never counts a pull request's author as its approver. Branch protection on private repositories needs
# a paid GitHub plan (Pro, Team or Enterprise).

set -euo pipefail

apply=false
args=()
for arg in "$@"; do
  if [[ "$arg" == "--apply" ]]; then apply=true; else args+=("$arg"); fi
done

repo="${args[0]:-$(gh repo view --json nameWithOwner -q .nameWithOwner)}"
branch="${args[1]:-main}"
checks="${SEAMS_REQUIRED_CHECKS:-fast-lane,merge-lane}"

contexts=$(printf '%s' "$checks" | awk -F, '{for (i=1;i<=NF;i++) printf "%s\"%s\"", (i>1?",":""), $i}')

payload=$(cat <<JSON
{
  "required_status_checks": { "strict": true, "contexts": [${contexts}] },
  "enforce_admins": true,
  "required_pull_request_reviews": {
    "required_approving_review_count": 1,
    "require_code_owner_reviews": true,
    "dismiss_stale_reviews": true
  },
  "restrictions": null,
  "allow_force_pushes": false,
  "allow_deletions": false,
  "required_conversation_resolution": true
}
JSON
)

echo "Repository: $repo"
echo "Branch:     $branch"
echo "Request:    PUT repos/$repo/branches/$branch/protection"
echo "$payload"

if [[ "$apply" != true ]]; then
  echo
  echo "Dry run. Re-run with --apply to send it."
  exit 0
fi

printf '%s' "$payload" | gh api --method PUT "repos/$repo/branches/$branch/protection" --input - >/dev/null
echo "Branch protection applied to $repo:$branch."
