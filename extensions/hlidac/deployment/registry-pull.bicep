targetScope = 'resourceGroup'

param foundryAccountName string
param foundryProjectName string
param registryName string

resource account 'Microsoft.CognitiveServices/accounts@2025-12-01' existing = {
  name: foundryAccountName
}

resource project 'Microsoft.CognitiveServices/accounts/projects@2025-12-01' existing = {
  parent: account
  name: foundryProjectName
}

resource registry 'Microsoft.ContainerRegistry/registries@2025-11-01' existing = {
  name: registryName
}

var acrPullRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')

resource pull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(registry.id, project.id, 'hlidac-acrpull', acrPullRoleId)
  scope: registry
  properties: {
    roleDefinitionId: acrPullRoleId
    principalId: project.identity.principalId
    principalType: 'ServicePrincipal'
  }
}

resource connection 'Microsoft.CognitiveServices/accounts/projects/connections@2025-12-01' = {
  parent: project
  name: 'hlidac-registry'
  properties: {
    category: 'ContainerRegistry'
    target: 'https://${registry.properties.loginServer}'
    authType: 'ManagedIdentity'
    isSharedToAll: true
    credentials: {
      clientId: project.identity.principalId
      resourceId: registry.id
    }
    metadata: {
      ResourceId: registry.id
    }
  }
}

output connectionResourceId string = connection.id
output pullRoleAssignmentId string = pull.id
output projectPrincipalId string = project.identity.principalId
