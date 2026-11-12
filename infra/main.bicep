targetScope = 'subscription'

@description('The only resource group this demo may deploy to.')
@allowed(['rg-microsoft-iq-demo'])
param resourceGroupName string = 'rg-microsoft-iq-demo'

@description('The only region this demo may deploy to.')
@allowed(['swedencentral'])
param location string = 'swedencentral'

@description('Chat model deployed for Karel: the primary, the previous primary kept for rollback, or the fallback.')
@allowed(['gpt-6.1-sol', 'gpt-5.5', 'gpt-5.4-mini'])
param chatModelName string = 'gpt-6.1-sol'

@description('Azure AI Search tier; must support agentic retrieval (not free).')
@allowed(['basic', 'standard'])
param searchSku string = 'basic'

@description('Fabric capacity SKU.')
@allowed(['F2', 'F4', 'F8'])
param fabricSku string = 'F2'

@description('UPNs of Fabric capacity administrators (admin and Jana); empty entries are ignored.')
param fabricAdmins array

@description('Object id of the deploying user (granted Azure AI User on the Foundry account).')
param principalId string = ''

@description('Tokens per minute (thousands) for each model deployment.')
param modelCapacity int = 50

@description('Tokens per minute (thousands) for the chat model deployment: karel-v3 web-search turns exceed 50k TPM and karel-v4 Work IQ turns hit 200k.')
param chatModelCapacity int = 500

@description('Tokens per minute (thousands) kept on the previous chat model (gpt-5.5) while it is only the rollback.')
param rollbackChatModelCapacity int = 500

var token = toLower(uniqueString(subscription().id, resourceGroupName))
var tags = { 'azd-env-name': 'microsoft-iq-demo', project: 'microsoft-iq-demo' }

resource rg 'Microsoft.Resources/resourceGroups@2024-03-01' = {
  name: resourceGroupName
  location: location
  tags: tags
}

module resources 'resources.bicep' = {
  name: 'miq-resources'
  scope: rg
  params: {
    location: location
    token: token
    tags: tags
    chatModelName: chatModelName
    searchSku: searchSku
    fabricSku: fabricSku
    fabricAdmins: fabricAdmins
    principalId: principalId
    modelCapacity: modelCapacity
    chatModelCapacity: chatModelCapacity
    rollbackChatModelCapacity: rollbackChatModelCapacity
  }
}

output AZURE_RESOURCE_GROUP string = rg.name
output AZURE_LOCATION string = location
output AZURE_AI_PROJECT_ENDPOINT string = resources.outputs.projectEndpoint
output AZURE_AI_ACCOUNT_NAME string = resources.outputs.accountName
output AZURE_AI_PROJECT_NAME string = resources.outputs.projectName
output AZURE_AI_SEARCH_ENDPOINT string = resources.outputs.searchEndpoint
output AZURE_AI_SEARCH_NAME string = resources.outputs.searchName
output FABRIC_CAPACITY_NAME string = resources.outputs.fabricCapacityName
output CHAT_MODEL_DEPLOYMENT string = chatModelName
output KB_MODEL_DEPLOYMENT string = 'gpt-4.1'
output EMBEDDING_MODEL_DEPLOYMENT string = 'text-embedding-3-large'
output APPLICATIONINSIGHTS_NAME string = resources.outputs.appInsightsName
output AZURE_STORAGE_ACCOUNT_NAME string = resources.outputs.storageName
