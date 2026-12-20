using './main.bicep'

// Set these four in your shell first. Nothing secret belongs in this file.
param adminAddress = readEnvironmentVariable('ADMIN_ADDRESS')
param sshPublicKey = readEnvironmentVariable('SSH_PUBLIC_KEY')
param alertEmail = readEnvironmentVariable('ALERT_EMAIL')
param databasePassword = readEnvironmentVariable('DATABASE_PASSWORD')
