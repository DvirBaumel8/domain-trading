#!/usr/bin/env bash
# Lets one workflow of this repository read our Google search numbers, and nothing else. Run once, in Google Cloud Shell, signed in to the
# company's Google account:   curl -fsSL https://raw.githubusercontent.com/DvirBaumel8/domain-trading/main/deploy/google/setup.sh | bash
# Free: no card, no billing account. No key is made, so there is none to keep or to lose: Google checks GitHub's own signature each time.
# Only `.github/workflows/google-numbers.yml` on `main` of this one repository is let in, and every day it asks for read access only.
# Safe to run again. To stop it all: delete the project in Google Cloud, or remove the reader in Search Console.
set -euo pipefail
REPO_ID=1403158337
WORKFLOW="DvirBaumel8/domain-trading/.github/workflows/google-numbers.yml@refs/heads/main"
main() {                         # one function: the shell reads all of it before a step starts
say() { printf '\n== %s\n' "$*"; }

PROJECT=$(gcloud projects list --filter='labels.use=search-numbers AND lifecycleState=ACTIVE' --format='value(projectId)' --limit=1)
if [ -z "$PROJECT" ]; then
  PROJECT="search-numbers-$(od -An -N4 -tu4 /dev/urandom | tr -d ' ')"
  say "Making the free project"
  gcloud projects create "$PROJECT" --name="Search numbers" --labels=use=search-numbers --quiet
fi
NUMBER=$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')
READER="reader@$PROJECT.iam.gserviceaccount.com"

say "Turning on the parts it needs"
gcloud services enable searchconsole.googleapis.com siteverification.googleapis.com iamcredentials.googleapis.com sts.googleapis.com iam.googleapis.com --project="$PROJECT" --quiet

say "Making the reader"
gcloud iam service-accounts describe "$READER" --project="$PROJECT" >/dev/null 2>&1 ||
  gcloud iam service-accounts create reader --display-name="Reads search numbers" --project="$PROJECT" --quiet

say "Letting in one workflow of our repository"
gcloud iam workload-identity-pools describe github --location=global --project="$PROJECT" >/dev/null 2>&1 ||
  gcloud iam workload-identity-pools create github --location=global --display-name="GitHub" --project="$PROJECT" --quiet
gcloud iam workload-identity-pools providers describe github --workload-identity-pool=github --location=global --project="$PROJECT" >/dev/null 2>&1 ||
  gcloud iam workload-identity-pools providers create-oidc github --workload-identity-pool=github --location=global --project="$PROJECT" --quiet \
    --issuer-uri="https://token.actions.githubusercontent.com" \
    --attribute-mapping="google.subject=assertion.sub,attribute.repository_id=assertion.repository_id" \
    --attribute-condition="assertion.repository_id == '$REPO_ID' && assertion.workflow_ref == '$WORKFLOW'"

bind() {
  gcloud iam service-accounts add-iam-policy-binding "$READER" --project="$PROJECT" --quiet --role=roles/iam.workloadIdentityUser \
    --member="principalSet://iam.googleapis.com/projects/$NUMBER/locations/global/workloadIdentityPools/github/attribute.repository_id/$REPO_ID" >/dev/null
}
for try in 1 2 3 4 5; do          # a new reader takes a few seconds to be known everywhere
  if bind; then break; fi
  if [ "$try" = 5 ]; then echo "STOPPED: the reader is not ready. Run the same line again in two minutes."; exit 1; fi
  sleep 10
done

say "DONE. Two things to copy"
echo "1. Add this reader in Search Console, letterheron.com, Settings, Users and permissions, as a RESTRICTED user:"
echo "$READER"
echo "2. Give DOM this line:"
echo "GOOGLE $NUMBER $PROJECT"
}
main </dev/null
