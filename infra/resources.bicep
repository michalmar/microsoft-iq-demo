param location string
param token string
param tags object
param chatModelName string
param searchSku string
param fabricSku string
param fabricAdmins array
param principalId string
param modelCapacity int
param chatModelCapacity int
param retainedChatModelCapacity int

var accountName = 'ais-miq-${token}'
var projectName = 'miq-demo'
var chatModelVersions = {
  'gpt-6.1-sol': '2026-09-29'
  'gpt-5.5': '2026-04-24'
  'gpt-5.4-mini': '2026-03-17'
}

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-miq-${token}'
  location: location
  tags: tags
  properties: {
    sku: { name: 'PerGB2018' }
    retentionInDays: 30
  }
}

resource appi 'Microsoft.Insights/components@2020-02-02' = {
  name: 'appi-miq-${token}'
  location: location
  tags: tags
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logs.id
  }
}

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'stmiq${token}'
  location: location
  tags: tags
  sku: { name: 'Standard_LRS' }
  kind: 'StorageV2'
  properties: {
    allowSharedKeyAccess: false
    allowBlobPublicAccess: false
    minimumTlsVersion: 'TLS1_2'
    supportsHttpsTrafficOnly: true
  }
}

resource search 'Microsoft.Search/searchServices@2024-06-01-preview' = {
  name: 'srch-miq-${token}'
  location: location
  tags: tags
  sku: { name: searchSku }
  identity: { type: 'SystemAssigned' }
  properties: {
    replicaCount: 1
    partitionCount: 1
    hostingMode: 'default'
    semanticSearch: 'free'
    authOptions: { aadOrApiKey: { aadAuthFailureMode: 'http401WithBearerChallenge' } }
  }
}

resource account 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: accountName
  location: location
  tags: tags
  kind: 'AIServices'
  sku: { name: 'S0' }
  identity: { type: 'SystemAssigned' }
  properties: {
    customSubDomainName: accountName
    allowProjectManagement: true
    disableLocalAuth: true
    publicNetworkAccess: 'Enabled'
  }
}

resource project 'Microsoft.CognitiveServices/accounts/projects@2025-06-01' = {
  parent: account
  name: projectName
  location: location
  tags: tags
  identity: { type: 'SystemAssigned' }
  properties: {
    displayName: 'Microsoft IQ demo'
    description: 'Karel agent versions v0-v4'
  }
}

resource traces 'Microsoft.CognitiveServices/accounts/projects/connections@2025-06-01' = {
  parent: project
  name: 'appinsights'
  properties: {
    category: 'AppInsights'
    target: appi.id
    authType: 'ApiKey'
    isSharedToAll: true
    credentials: { key: appi.properties.ConnectionString }
    metadata: { ApiType: 'Azure', ResourceId: appi.id }
  }
}

resource chatDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: account
  name: chatModelName
  sku: { name: 'GlobalStandard', capacity: chatModelCapacity }
  properties: {
    model: {
      format: 'OpenAI'
      name: chatModelName
      version: chatModelVersions[chatModelName]
    }
  }
  dependsOn: [project]
}

// gpt-5.5 and gpt-6.1-sol both stay deployed at their own capacity whichever one MIQ_CHAT_MODEL selects,
// so switching between them never needs re-provisioning and an infra stage never drops or resizes the other.
resource retainedGpt55Deployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = if (chatModelName != 'gpt-5.5') {
  parent: account
  name: 'gpt-5.5'
  sku: { name: 'GlobalStandard', capacity: retainedChatModelCapacity }
  properties: {
    model: { format: 'OpenAI', name: 'gpt-5.5', version: chatModelVersions['gpt-5.5'] }
  }
  dependsOn: [chatDeployment]
}

resource retainedGpt61SolDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = if (chatModelName != 'gpt-6.1-sol') {
  parent: account
  name: 'gpt-6.1-sol'
  sku: { name: 'GlobalStandard', capacity: retainedChatModelCapacity }
  properties: {
    model: { format: 'OpenAI', name: 'gpt-6.1-sol', version: chatModelVersions['gpt-6.1-sol'] }
  }
  dependsOn: [retainedGpt55Deployment]
}

// Fallback chat model stays deployed so MIQ_CHAT_MODEL can flip without re-provisioning.
resource fallbackDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = if (chatModelName != 'gpt-5.4-mini') {
  parent: account
  name: 'gpt-5.4-mini'
  sku: { name: 'GlobalStandard', capacity: modelCapacity }
  properties: {
    model: { format: 'OpenAI', name: 'gpt-5.4-mini', version: '2026-03-17' }
  }
  dependsOn: [retainedGpt61SolDeployment]
}

resource kbDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: account
  name: 'gpt-4.1'
  sku: { name: 'GlobalStandard', capacity: modelCapacity }
  properties: {
    model: { format: 'OpenAI', name: 'gpt-4.1', version: '2025-04-14' }
  }
  dependsOn: [fallbackDeployment]
}

resource embeddingDeployment 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = {
  parent: account
  name: 'text-embedding-3-large'
  sku: { name: 'GlobalStandard', capacity: modelCapacity }
  properties: {
    model: { format: 'OpenAI', name: 'text-embedding-3-large', version: '1' }
  }
  dependsOn: [kbDeployment]
}

resource fabric 'Microsoft.Fabric/capacities@2023-11-01' = {
  name: 'fabmiq${token}'
  location: location
  tags: tags
  sku: { name: fabricSku, tier: 'Fabric' }
  properties: {
    administration: { members: filter(fabricAdmins, a => !empty(a)) }
  }
}

var azureAiUser = '53ca6127-db72-4b80-b1b0-d745d6d5456d'
resource aiUser 'Microsoft.Authorization/roleAssignments@2022-04-01' = if (!empty(principalId)) {
  scope: account
  name: guid(account.id, principalId, azureAiUser)
  properties: {
    principalId: principalId
    principalType: 'User'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', azureAiUser)
  }
}

output accountName string = account.name
output projectName string = project.name
output projectEndpoint string = 'https://${account.name}.services.ai.azure.com/api/projects/${project.name}'
output searchEndpoint string = 'https://${search.name}.search.windows.net'
output searchName string = search.name
output fabricCapacityName string = fabric.name
output appInsightsName string = appi.name
output storageName string = storage.name
