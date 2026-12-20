// The Azure environment for CivicLoop: one small server, a managed database that
// has no public address, a vault for secrets, and alerts.
//
//   az deployment group create -g civicloop -f infra/azure/main.bicep -p infra/azure/main.bicepparam

@description('Region for every resource')
param location string = resourceGroup().location

@description('Short name used in every resource name')
@minLength(3)
@maxLength(12)
param prefix string = 'civicloop'

@description('The only address allowed to open an SSH session, such as 203.0.113.7/32')
param adminAddress string

@description('Public SSH key. Password sign-in is off')
param sshPublicKey string

@description('Where alerts go')
param alertEmail string

@description('Letters and digits only, because it becomes part of a connection address')
@secure()
@minLength(16)
param databasePassword string

@description('Both sizes are in the Azure for Students and free-account offers. Check the offer before deploying')
param serverSize string = 'Standard_B2ats_v2'
param databaseSize string = 'Standard_B1ms'

var suffix = take(uniqueString(resourceGroup().id), 6)
var tags = { project: 'CivicLoop 311', purpose: 'student portfolio, simulated data only' }

// ---------- network ----------

resource nsg 'Microsoft.Network/networkSecurityGroups@2024-05-01' = {
  name: '${prefix}-nsg'
  location: location
  tags: tags
  properties: {
    securityRules: [
      {
        name: 'web'
        properties: { priority: 100, direction: 'Inbound', access: 'Allow', protocol: 'Tcp', sourceAddressPrefix: 'Internet', sourcePortRange: '*', destinationAddressPrefix: '*', destinationPortRanges: ['80', '443'] }
      }
      {
        name: 'ssh-from-admin-only'
        properties: { priority: 110, direction: 'Inbound', access: 'Allow', protocol: 'Tcp', sourceAddressPrefix: adminAddress, sourcePortRange: '*', destinationAddressPrefix: '*', destinationPortRange: '22' }
      }
    ]
  }
}

resource vnet 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: '${prefix}-vnet'
  location: location
  tags: tags
  properties: {
    addressSpace: { addressPrefixes: ['10.20.0.0/16'] }
    subnets: [
      { name: 'server', properties: { addressPrefix: '10.20.1.0/24', networkSecurityGroup: { id: nsg.id } } }
      {
        name: 'database'
        properties: {
          addressPrefix: '10.20.2.0/28'
          delegations: [{ name: 'postgres', properties: { serviceName: 'Microsoft.DBforPostgreSQL/flexibleServers' } }]
        }
      }
    ]
  }

  resource serverSubnet 'subnets' existing = { name: 'server' }
  resource databaseSubnet 'subnets' existing = { name: 'database' }
}

resource publicIp 'Microsoft.Network/publicIPAddresses@2024-05-01' = {
  name: '${prefix}-ip'
  location: location
  tags: tags
  sku: { name: 'Standard' }
  properties: { publicIPAllocationMethod: 'Static', dnsSettings: { domainNameLabel: '${prefix}-${suffix}' } }
}

resource nic 'Microsoft.Network/networkInterfaces@2024-05-01' = {
  name: '${prefix}-nic'
  location: location
  tags: tags
  properties: {
    ipConfigurations: [{ name: 'main', properties: { subnet: { id: vnet::serverSubnet.id }, publicIPAddress: { id: publicIp.id } } }]
  }
}

// ---------- server ----------

resource server 'Microsoft.Compute/virtualMachines@2024-07-01' = {
  name: '${prefix}-vm'
  location: location
  tags: tags
  identity: { type: 'SystemAssigned' }
  properties: {
    hardwareProfile: { vmSize: serverSize }
    storageProfile: {
      imageReference: { publisher: 'Canonical', offer: 'ubuntu-24_04-lts', sku: 'server', version: 'latest' }
      osDisk: { createOption: 'FromImage', diskSizeGB: 64, managedDisk: { storageAccountType: 'Premium_LRS' } }
    }
    osProfile: {
      computerName: prefix
      #disable-next-line adminusername-should-not-be-literal // cloud-init.yaml uses the same name; only a key can sign in
      adminUsername: 'azureuser'
      customData: loadFileAsBase64('cloud-init.yaml')
      linuxConfiguration: {
        disablePasswordAuthentication: true
        ssh: { publicKeys: [{ path: '/home/azureuser/.ssh/authorized_keys', keyData: sshPublicKey }] }
      }
    }
    securityProfile: { securityType: 'TrustedLaunch', uefiSettings: { secureBootEnabled: true, vTpmEnabled: true } }
    networkProfile: { networkInterfaces: [{ id: nic.id }] }
  }
}

// ---------- database ----------

resource dns 'Microsoft.Network/privateDnsZones@2024-06-01' = {
  name: '${prefix}.private.postgres.database.azure.com'
  location: 'global'
  tags: tags

  resource link 'virtualNetworkLinks' = {
    name: 'vnet'
    location: 'global'
    properties: { registrationEnabled: false, virtualNetwork: { id: vnet.id } }
  }
}

resource database 'Microsoft.DBforPostgreSQL/flexibleServers@2024-08-01' = {
  name: '${prefix}-db-${suffix}'
  location: location
  tags: tags
  sku: { name: databaseSize, tier: 'Burstable' }
  properties: {
    version: '16'
    administratorLogin: 'civicadmin'
    administratorLoginPassword: databasePassword
    storage: { storageSizeGB: 32, autoGrow: 'Disabled' }
    backup: { backupRetentionDays: 7, geoRedundantBackup: 'Disabled' }
    network: { delegatedSubnetResourceId: vnet::databaseSubnet.id, privateDnsZoneArmResourceId: dns.id }
  }
  dependsOn: [dns::link]

  resource db 'databases' = { name: 'civicloop' }
}

// ---------- secrets: the server reads them with its own identity, not a password ----------

resource vault 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: '${prefix}-kv-${suffix}'
  location: location
  tags: tags
  properties: {
    sku: { family: 'A', name: 'standard' }
    tenantId: subscription().tenantId
    enableRbacAuthorization: true
    enableSoftDelete: true
  }

  resource databaseSecret 'secrets' = { name: 'POSTGRES-PASSWORD', properties: { value: databasePassword } }
}

var readSecrets = subscriptionResourceId('Microsoft.Authorization/roleDefinitions', '4633458b-17de-408a-b874-0445c86b69e6')
resource vaultAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(vault.id, server.id, readSecrets)
  scope: vault
  properties: { roleDefinitionId: readSecrets, principalId: server.identity.principalId, principalType: 'ServicePrincipal' }
}

// ---------- alerts ----------

resource people 'Microsoft.Insights/actionGroups@2023-01-01' = {
  name: '${prefix}-alerts'
  location: 'global'
  tags: tags
  properties: { groupShortName: 'civicloop', enabled: true, emailReceivers: [{ name: 'owner', emailAddress: alertEmail, useCommonAlertSchema: true }] }
}

resource serverDown 'Microsoft.Insights/metricAlerts@2018-03-01' = {
  name: '${prefix}-server-down'
  location: 'global'
  tags: tags
  properties: {
    description: 'The server has not answered Azure for 5 minutes. See docs/technical/runbook.md'
    severity: 1
    enabled: true
    scopes: [server.id]
    evaluationFrequency: 'PT1M'
    windowSize: 'PT5M'
    criteria: {
      'odata.type': 'Microsoft.Azure.Monitor.SingleResourceMultipleMetricCriteria'
      allOf: [{ name: 'available', criterionType: 'StaticThresholdCriterion', metricNamespace: 'Microsoft.Compute/virtualMachines', metricName: 'VmAvailabilityMetric', operator: 'LessThan', threshold: 1, timeAggregation: 'Average' }]
    }
    actions: [{ actionGroupId: people.id }]
  }
}

output address string = publicIp.properties.dnsSettings.fqdn
output vaultName string = vault.name
output databaseHost string = database.properties.fullyQualifiedDomainName
