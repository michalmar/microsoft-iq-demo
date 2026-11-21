#!/usr/bin/env bash
set -euo pipefail

# Incremental deployment for the Contoso Moravia ERP + Karel (v0-v4) web application.
# Does NOT touch existing Foundry models/agents, Fabric, Search, or Storage resources.

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/../.." && pwd)"

RESOURCE_GROUP="${AZURE_RESOURCE_GROUP:-rg-microsoft-iq-demo}"
LOCATION="${AZURE_LOCATION:-swedencentral}"
ENV_NAME="${AZURE_ENV_NAME:-miq-demo}"
TENANT_ID="${AZURE_TENANT_ID:-a7b1484c-f66a-496a-b1cf-35631a50396c}"
SUBSCRIPTION_ID="${AZURE_SUBSCRIPTION_ID:-7bc68c68-f434-49ad-ab3e-b883ec39da86}"
APP_DISPLAY_NAME="${ENTRA_APP_DISPLAY_NAME:-miq-demo-webapp}"
IMAGE_TAG="${IMAGE_TAG:-$(git -C "${REPO_ROOT}" rev-parse --short HEAD)-$(date -u +%Y%m%d%H%M%S)}"

# Azure Machine Learning Services / Foundry resource app & delegated user_impersonation scope
FOUNDRY_RESOURCE_APP_ID="18a66f5f-dbdf-4c17-9dd7-1634712a9cbe"
FOUNDRY_USER_IMPERSONATION_SCOPE_ID="1a7925b5-f871-417a-9b8b-303f9f29fa10"

echo "==> Verifying Azure CLI subscription and tenant..."
ACTIVE_SUB="$(az account show --query id -o tsv)"
ACTIVE_TENANT="$(az account show --query tenantId -o tsv)"
if [[ "${ACTIVE_SUB}" != "${SUBSCRIPTION_ID}" || "${ACTIVE_TENANT}" != "${TENANT_ID}" ]]; then
  echo "ERROR: Expected subscription ${SUBSCRIPTION_ID} / tenant ${TENANT_ID}, got ${ACTIVE_SUB} / ${ACTIVE_TENANT}." >&2
  exit 1
fi

echo "==> Step 1/4: Deploying webapp foundation (Managed Identity, ACR, RBAC, Container Apps Environment)..."
FOUNDATION_JSON="$(az deployment group create \
  --resource-group "${RESOURCE_GROUP}" \
  --name "miq-webapp-foundation" \
  --template-file "${SCRIPT_DIR}/main.bicep" \
  --parameters \
    location="${LOCATION}" \
    projectName="${ENV_NAME}" \
    entraTenantId="${TENANT_ID}" \
    deployContainerApp=false \
    containerImage="mcr.microsoft.com/k8se/quickstart:latest" \
  --query properties.outputs \
  -o json)"

ACR_NAME="$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["acrName"]["value"])' <<<"${FOUNDATION_JSON}")"
ACR_LOGIN_SERVER="$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["acrLoginServer"]["value"])' <<<"${FOUNDATION_JSON}")"
UAMI_PRINCIPAL_ID="$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["uamiPrincipalId"]["value"])' <<<"${FOUNDATION_JSON}")"
EXPECTED_APP_URL="$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["expectedAppUrl"]["value"])' <<<"${FOUNDATION_JSON}")"

echo "    ACR: ${ACR_LOGIN_SERVER}"
echo "    UAMI Principal ID: ${UAMI_PRINCIPAL_ID}"
echo "    Expected HTTPS URL: ${EXPECTED_APP_URL}"

echo "==> Step 2/4: Building container image in Azure Container Registry (${ACR_NAME})..."
az acr build \
  --registry "${ACR_NAME}" \
  --image "miq-demo-webapp:${IMAGE_TAG}" \
  --image "miq-demo-webapp:latest" \
  "${REPO_ROOT}"

FULL_IMAGE="${ACR_LOGIN_SERVER}/miq-demo-webapp:${IMAGE_TAG}"

echo "==> Step 3/4: Ensuring single-tenant Entra App Registration + Managed Identity Federated Credential..."
REDIRECT_PROD="${EXPECTED_APP_URL}/auth/callback"
REDIRECT_LOCAL="http://localhost:8000/auth/callback"

EXISTING_APP_JSON="$(az rest --method GET \
  --url "https://graph.microsoft.com/v1.0/applications?\$filter=displayName eq '${APP_DISPLAY_NAME}'&\$select=id,appId,displayName" \
  -o json)"

APP_OBJECT_ID="$(python3 -c 'import json,sys; v=json.loads(sys.stdin.read()).get("value",[]); print(v[0]["id"] if v else "")' <<<"${EXISTING_APP_JSON}")"
ENTRA_CLIENT_ID="$(python3 -c 'import json,sys; v=json.loads(sys.stdin.read()).get("value",[]); print(v[0]["appId"] if v else "")' <<<"${EXISTING_APP_JSON}")"

APP_BODY="$(python3 - "${APP_DISPLAY_NAME}" "${REDIRECT_PROD}" "${REDIRECT_LOCAL}" "${FOUNDRY_RESOURCE_APP_ID}" "${FOUNDRY_USER_IMPERSONATION_SCOPE_ID}" <<'PY'
import json, sys
display_name, redirect_prod, redirect_local, foundry_app, foundry_scope = sys.argv[1:6]
print(json.dumps({
    "displayName": display_name,
    "signInAudience": "AzureADMyOrg",
    "web": {
        "redirectUris": [redirect_prod, redirect_local],
        "implicitGrantSettings": {
            "enableAccessTokenIssuance": False,
            "enableIdTokenIssuance": False,
        },
    },
    "requiredResourceAccess": [
        {
            "resourceAppId": foundry_app,
            "resourceAccess": [
                {"id": foundry_scope, "type": "Scope"},
            ],
        },
        {
            "resourceAppId": "00000003-0000-0000-c000-000000000000",
            "resourceAccess": [
                {"id": "37f7f235-527c-4136-accd-4a02d197296e", "type": "Scope"},
                {"id": "14dad69e-099b-42c9-810b-d002981feec1", "type": "Scope"},
                {"id": "7427e0e9-2fba-42fe-b0c0-848c9e6a8182", "type": "Scope"},
            ],
        },
    ],
}))
PY
)"

if [[ -z "${APP_OBJECT_ID}" ]]; then
  CREATED_APP="$(az rest --method POST \
    --url "https://graph.microsoft.com/v1.0/applications" \
    --headers "Content-Type=application/json" \
    --body "${APP_BODY}" \
    -o json)"
  APP_OBJECT_ID="$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["id"])' <<<"${CREATED_APP}")"
  ENTRA_CLIENT_ID="$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["appId"])' <<<"${CREATED_APP}")"
else
  az rest --method PATCH \
    --url "https://graph.microsoft.com/v1.0/applications/${APP_OBJECT_ID}" \
    --headers "Content-Type=application/json" \
    --body "${APP_BODY}"
fi

# Ensure enterprise Service Principal exists in tenant
SP_CHECK="$(az rest --method GET \
  --url "https://graph.microsoft.com/v1.0/servicePrincipals?\$filter=appId eq '${ENTRA_CLIENT_ID}'&\$select=id" \
  -o json)"
SP_ID="$(python3 -c 'import json,sys; v=json.loads(sys.stdin.read()).get("value",[]); print(v[0]["id"] if v else "")' <<<"${SP_CHECK}")"
if [[ -z "${SP_ID}" ]]; then
  az rest --method POST \
    --url "https://graph.microsoft.com/v1.0/servicePrincipals" \
    --headers "Content-Type=application/json" \
    --body "{\"appId\": \"${ENTRA_CLIENT_ID}\"}" >/dev/null
fi

# Ensure Managed Identity Federated Identity Credential (zero client secrets)
FIC_NAME="aca-uami-token-exchange"
FIC_LIST="$(az rest --method GET \
  --url "https://graph.microsoft.com/v1.0/applications/${APP_OBJECT_ID}/federatedIdentityCredentials" \
  -o json)"
FIC_ID="$(python3 -c 'import json,sys; v=[x["id"] for x in json.loads(sys.stdin.read()).get("value",[]) if x.get("name")=="aca-uami-token-exchange"]; print(v[0] if v else "")' <<<"${FIC_LIST}")"

FIC_BODY="$(python3 - "${FIC_NAME}" "${TENANT_ID}" "${UAMI_PRINCIPAL_ID}" <<'PY'
import json, sys
name, tenant_id, subject = sys.argv[1:4]
print(json.dumps({
    "name": name,
    "issuer": f"https://login.microsoftonline.com/{tenant_id}/v2.0",
    "subject": subject,
    "description": "ACA User-Assigned Managed Identity confidential client assertion",
    "audiences": ["api://AzureADTokenExchange"],
}))
PY
)"

if [[ -z "${FIC_ID}" ]]; then
  az rest --method POST \
    --url "https://graph.microsoft.com/v1.0/applications/${APP_OBJECT_ID}/federatedIdentityCredentials" \
    --headers "Content-Type=application/json" \
    --body "${FIC_BODY}" >/dev/null
else
  az rest --method PATCH \
    --url "https://graph.microsoft.com/v1.0/applications/${APP_OBJECT_ID}/federatedIdentityCredentials/${FIC_ID}" \
    --headers "Content-Type=application/json" \
    --body "${FIC_BODY}" >/dev/null
fi

echo "==> Step 4/4: Deploying Azure Container App (${FULL_IMAGE})..."
APP_DEPLOY_JSON="$(az deployment group create \
  --resource-group "${RESOURCE_GROUP}" \
  --name "miq-webapp-app" \
  --template-file "${SCRIPT_DIR}/main.bicep" \
  --parameters \
    location="${LOCATION}" \
    projectName="${ENV_NAME}" \
    entraTenantId="${TENANT_ID}" \
    deployContainerApp=true \
    containerImage="${FULL_IMAGE}" \
    entraClientId="${ENTRA_CLIENT_ID}" \
  --query properties.outputs \
  -o json)"

APP_FQDN="$(python3 -c 'import json,sys; print(json.loads(sys.stdin.read())["containerAppFqdn"]["value"])' <<<"${APP_DEPLOY_JSON}")"
APP_URL="https://${APP_FQDN}"
echo "==> Deployment complete: ${APP_URL}"
