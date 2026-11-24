# AWS Cloud Platform Deployment Tracking API

FastAPI deployment tracking API provisioned with Terraform and deployed to Amazon ECS Fargate.

## API key setup

Terraform creates the Secrets Manager secret metadata. It does not store or manage the secret value.

Before deploying the ECS service, create the secret value in AWS Secrets Manager:

1. Open the AWS Console.
2. Go to **Secrets Manager** in `ap-south-1`.
3. Open `dev-cloud-platform-api-key`.
4. Choose **Retrieve secret value**, then **Edit**.
5. Store the API key as a plain-text secret value.
6. Do not add the secret value to Terraform variables, GitHub variables or secrets, Docker files, source code, or commit history.

The ECS task definition maps the complete secret value to the application environment variable `API_KEY`. The application fails closed when the environment variable is missing or empty.

For PowerShell setup or rotation, the AWS Console is preferred. Alternatively, AWS Tools for PowerShell passes the value through the cmdlet rather than a plaintext command-line argument. Install `AWS.Tools.SecretsManager` if needed, and avoid running this in a recorded PowerShell transcript:

```powershell
$apiKey = Read-Host "Enter the API key" -AsSecureString
$apiKeyPlainText = [System.Net.NetworkCredential]::new("", $apiKey).Password
Write-SECSecretValue -SecretId dev-cloud-platform-api-key -SecretString $apiKeyPlainText
Remove-Variable apiKey, apiKeyPlainText
```

The plaintext exists briefly in PowerShell process memory while the secret is updated.

After rotating the secret, deploy or restart ECS tasks so they retrieve the current value.

## API key rotation

1. Generate a new strong API key outside the repository.
2. Update the secret value in AWS Secrets Manager.
3. Deploy or force a new ECS deployment to start tasks with the new value.
4. Update API clients and revoke the previous key only after they are updated.

## Local testing

```powershell
$env:API_KEY = "local-test-key"
.venv\Scripts\pytest.exe -v
```
