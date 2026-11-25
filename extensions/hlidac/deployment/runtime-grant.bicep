targetScope = 'resourceGroup'

param storageAccountName string
param tableName string = 'hlidacclaims'

@description('Object/principal ID of the actual current hired instance agent identity, not blueprint/client ID, project MI or a person.')
param runtimePrincipalId string

resource store 'Microsoft.Storage/storageAccounts@2023-05-01' existing = {
  name: storageAccountName
}

resource tableService 'Microsoft.Storage/storageAccounts/tableServices@2023-05-01' existing = {
  parent: store
  name: 'default'
}

resource claims 'Microsoft.Storage/storageAccounts/tableServices/tables@2023-05-01' existing = {
  parent: tableService
  name: tableName
}

var tableContributorRole = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '0a9a7e1f-b9d0-4cc4-a60d-0319b160aaa3')

resource runtimeGrant 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(claims.id, runtimePrincipalId, tableContributorRole)
  scope: claims
  properties: {
    principalId: runtimePrincipalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: tableContributorRole
  }
}

output roleAssignmentId string = runtimeGrant.id
output tableScope string = claims.id
