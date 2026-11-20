using './main.bicep'

param location = 'swedencentral'
param projectName = 'miq-demo'
param acrSku = 'Basic'
param deployContainerApp = true
param containerImage = 'crmiqwpztnyltbku34.azurecr.io/miq-demo-webapp:latest'
param entraClientId = ''
