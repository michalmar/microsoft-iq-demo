targetScope = 'resourceGroup'

@description('NEW dedicated account only. Never supply the original demo storage name.')
@minLength(3)
@maxLength(24)
param storageAccountName string = 'sthlidac${uniqueString(resourceGroup().id, 'hlidac-shared-claims')}'

param location string = resourceGroup().location

@minLength(3)
@maxLength(63)
param tableName string = 'hlidacclaims'

resource store 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageAccountName
  location: location
  kind: 'StorageV2'
  sku: {
    name: 'Standard_LRS'
  }
  tags: {
    workload: 'karel-hlidac-dodavek'
  }
  properties: {
    allowSharedKeyAccess: false
    defaultToOAuthAuthentication: true
    allowBlobPublicAccess: false
    supportsHttpsTrafficOnly: true
    minimumTlsVersion: 'TLS1_2'
    publicNetworkAccess: 'Enabled'
    networkAcls: {
      bypass: 'None'
      defaultAction: 'Allow'
    }
  }
}

resource tableService 'Microsoft.Storage/storageAccounts/tableServices@2023-05-01' = {
  parent: store
  name: 'default'
}

resource claims 'Microsoft.Storage/storageAccounts/tableServices/tables@2023-05-01' = {
  parent: tableService
  name: tableName
}

output tableEndpoint string = store.properties.primaryEndpoints.table
output tableResourceId string = claims.id
output dedicatedStorageAccountName string = store.name
