targetScope = 'resourceGroup'

@description('Azure region for deployment (must match existing rg-microsoft-iq-demo resources).')
param location string

@description('Foundry project name inside the existing Foundry account.')
param projectName string = 'miq-demo'

@description('Container Registry SKU tier.')
param acrSku string = 'Basic'

@description('Deploy the Container App resource (false during initial ACR/identity bootstrap before image push).')
param deployContainerApp bool = true

@description('Full container image reference in ACR (e.g., crmiq<token>.azurecr.io/miq-demo-webapp:<tag>).')
param containerImage string

@description('Single-tenant Entra App Registration client ID trusting the User-Assigned Managed Identity via Federated Identity Credential.')
param entraClientId string = ''

@description('Entra tenant ID restricting sign-in to the demo tenant.')
param entraTenantId string = subscription().tenantId

@description('CPU cores allocated to the single demo replica.')
param containerCpu string = '0.5'

@description('Memory allocated to the single demo replica.')
param containerMemory string = '1Gi'

var token = toLower(uniqueString(subscription().id, resourceGroup().name))
var tags = {
  'azd-env-name': 'microsoft-iq-demo'
  project: 'microsoft-iq-demo'
  component: 'webapp'
}

var foundryAccountName = 'ais-miq-${token}'
var logWorkspaceName = 'log-miq-${token}'
var uamiName = 'id-miq-webapp-${token}'
var acrName = 'crmiq${token}'
var caeName = 'cae-miq-${token}'
var containerAppName = 'ca-miq-webapp-${token}'
var projectEndpoint = 'https://${foundryAccountName}.services.ai.azure.com/api/projects/${projectName}'

var acrPullRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '7f951dda-4ed3-4680-a7ca-43fe172d538d')
var azureAiUserRoleId = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '53ca6127-db72-4b80-b1b0-d745d6d5456d')

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' existing = {
  name: logWorkspaceName
}

resource foundryAccount 'Microsoft.CognitiveServices/accounts@2025-06-01' existing = {
  name: foundryAccountName
}

resource uami 'Microsoft.ManagedIdentity/userAssignedIdentities@2024-11-30' = {
  name: uamiName
  location: location
  tags: tags
}

resource acr 'Microsoft.ContainerRegistry/registries@2025-11-01' = {
  name: acrName
  location: location
  tags: tags
  sku: {
    name: acrSku
  }
  properties: {
    adminUserEnabled: false
    anonymousPullEnabled: false
    publicNetworkAccess: 'Enabled'
  }
}

resource acrPullRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(acr.id, uami.id, '7f951dda-4ed3-4680-a7ca-43fe172d538d')
  scope: acr
  properties: {
    roleDefinitionId: acrPullRoleId
    principalId: uami.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource foundryUserRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(foundryAccount.id, uami.id, '53ca6127-db72-4b80-b1b0-d745d6d5456d')
  scope: foundryAccount
  properties: {
    roleDefinitionId: azureAiUserRoleId
    principalId: uami.properties.principalId
    principalType: 'ServicePrincipal'
  }
}

resource cae 'Microsoft.App/managedEnvironments@2026-07-01' = {
  name: caeName
  location: location
  tags: tags
  properties: {
    workloadProfiles: [
      {
        name: 'Consumption'
        workloadProfileType: 'Consumption'
      }
    ]
    appLogsConfiguration: {
      destination: 'log-analytics'
      logAnalyticsConfiguration: {
        customerId: logs.properties.customerId
        sharedKey: logs.listKeys().primarySharedKey
      }
    }
  }
}

resource webapp 'Microsoft.App/containerApps@2026-07-01' = if (deployContainerApp) {
  name: containerAppName
  location: location
  tags: tags
  identity: {
    type: 'UserAssigned'
    userAssignedIdentities: {
      '${uami.id}': {}
    }
  }
  dependsOn: [
    acrPullRole
    foundryUserRole
  ]
  properties: {
    managedEnvironmentId: cae.id
    workloadProfileName: 'Consumption'
    configuration: {
      activeRevisionsMode: 'Single'
      ingress: {
        external: true
        targetPort: 8000
        transport: 'auto'
        allowInsecure: false
        stickySessions: {
          affinity: 'sticky'
        }
      }
      registries: [
        {
          server: acr.properties.loginServer
          identity: uami.id
        }
      ]
    }
    template: {
      containers: [
        {
          name: 'miq-demo-webapp'
          image: containerImage
          resources: {
            cpu: json(containerCpu)
            memory: containerMemory
          }
          env: [
            {
              name: 'PORT'
              value: '8000'
            }
            {
              name: 'AZURE_AI_PROJECT_ENDPOINT'
              value: projectEndpoint
            }
            {
              name: 'AZURE_CLIENT_ID'
              value: uami.properties.clientId
            }
            {
              name: 'ENTRA_TENANT_ID'
              value: entraTenantId
            }
            {
              name: 'ENTRA_CLIENT_ID'
              value: entraClientId
            }
            {
              name: 'PUBLIC_BASE_URL'
              value: 'https://${containerAppName}.${cae.properties.defaultDomain}'
            }
            {
              name: 'MIQ_COOKIE_SECURE'
              value: 'true'
            }
          ]
          probes: [
            {
              type: 'Startup'
              httpGet: {
                path: '/api/healthz'
                port: 8000
              }
              initialDelaySeconds: 2
              periodSeconds: 5
              failureThreshold: 12
            }
            {
              type: 'Liveness'
              httpGet: {
                path: '/api/healthz'
                port: 8000
              }
              initialDelaySeconds: 10
              periodSeconds: 30
              failureThreshold: 3
            }
            {
              type: 'Readiness'
              httpGet: {
                path: '/api/healthz'
                port: 8000
              }
              initialDelaySeconds: 2
              periodSeconds: 10
              failureThreshold: 3
            }
          ]
        }
      ]
      scale: {
        minReplicas: 1
        maxReplicas: 1
      }
    }
  }
}

output token string = token
output uamiId string = uami.id
output uamiName string = uami.name
output uamiClientId string = uami.properties.clientId
output uamiPrincipalId string = uami.properties.principalId
output acrId string = acr.id
output acrName string = acr.name
output acrLoginServer string = acr.properties.loginServer
output caeId string = cae.id
output caeName string = cae.name
output caeDefaultDomain string = cae.properties.defaultDomain
output containerAppName string = containerAppName
output expectedAppUrl string = 'https://${containerAppName}.${cae.properties.defaultDomain}'
output containerAppId string = deployContainerApp ? webapp!.id : ''
output containerAppFqdn string = deployContainerApp ? webapp!.properties.configuration.ingress.fqdn : ''
