# AWS Cloud Deployment Platform

A cloud-native deployment tracking platform built using **FastAPI, Docker, AWS, Terraform, and GitHub Actions**. The project demonstrates infrastructure provisioning, containerized application deployment, API development, and automated CI/CD on AWS.

## Project Overview

The platform provides a REST API to manage deployment records. It is deployed on AWS ECS Fargate and uses Amazon DynamoDB for persistent storage.

Infrastructure is provisioned using Terraform, while GitHub Actions automates the Docker build, image publishing, and ECS deployment process.

## Architecture

```text
                 Developer
                     |
                     v
                GitHub Repo
                     |
                     v
              GitHub Actions
                     |
              AWS IAM OIDC
                     |
                     v
              Docker Build
                     |
                     v
                 Amazon ECR
                     |
                     v
             Amazon ECS Fargate
                     |
                     v
          Application Load Balancer
                     |
                     v
                FastAPI App
                     |
                     v
                DynamoDB
```

Infrastructure provisioning is managed separately using Terraform.

## Technology Stack

| Category | Technologies |
|---|---|
| Backend | Python, FastAPI |
| Containerization | Docker |
| Compute | AWS ECS Fargate |
| Container Registry | Amazon ECR |
| Database | Amazon DynamoDB |
| Networking | AWS VPC, Subnets, Internet Gateway |
| Load Balancing | Application Load Balancer |
| Security | IAM, AWS Secrets Manager |
| Infrastructure as Code | Terraform |
| CI/CD | GitHub Actions, AWS OIDC |
| API Documentation | Swagger UI |

## Features

- REST API for deployment record management.
- Create, retrieve, list, and update deployment records.
- API-key authentication using the `X-API-Key` header.
- Persistent storage using Amazon DynamoDB.
- Docker-based application containerization.
- AWS ECS Fargate deployment.
- Application health checks through the load balancer.
- Automated CI/CD using GitHub Actions.
- AWS authentication through OIDC without long-lived AWS credentials.
- Infrastructure provisioning using Terraform.

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/health` | Application health check |
| POST | `/deployments` | Create a deployment |
| GET | `/deployments` | Retrieve deployment records |
| GET | `/deployments/{deployment_id}` | Retrieve a specific deployment |
| PATCH | `/deployments/{deployment_id}` | Update deployment status |

Protected deployment endpoints require an API key.

## Deployment Statuses

The API supports the following deployment statuses:

- `PENDING`
- `IN_PROGRESS`
- `SUCCESS`
- `FAILED`

## CI/CD Workflow

The GitHub Actions workflow automates the deployment process:

1. Triggered by a push to the main branch or manual workflow execution.
2. Authenticates with AWS using GitHub OIDC.
3. Builds the Docker image.
4. Pushes the image to Amazon ECR.
5. Registers an updated ECS task definition.
6. Deploys the updated task definition to Amazon ECS.
7. Waits for ECS service stability and verifies the deployment.

## Testing

The application was tested through Swagger UI and its deployed AWS endpoint.

Verified operations:

- POST deployment — `201 Created`
- GET all deployments — `200 OK`
- GET deployment by ID — `200 OK`
- PATCH deployment — `200 OK`
- Health check — `200 OK`

The automated application test suite also passed.

## Infrastructure

Terraform provisions the AWS infrastructure, including:

- Custom VPC and subnets.
- Internet Gateway and routing.
- Security groups.
- Application Load Balancer.
- ECS cluster and Fargate service.
- ECR repository.
- DynamoDB table.
- IAM roles and policies.

## Security

- API-key authentication for deployment operations.
- API key stored in AWS Secrets Manager.
- GitHub Actions uses OIDC-based AWS authentication.
- IAM roles follow resource-specific permissions where applicable.
- Application ingress is restricted by security group rules.

**Note:** This project uses HTTP for its demonstration endpoint and does not currently configure a custom domain or HTTPS. It is a learning and demonstration project, not a production-ready deployment.

## Project Structure

```text
aws-cloud-platform/
│
├── app/
│   ├── main.py
│   ├── config.py
│   ├── auth.py
│   ├── routes/
│   └── repositories/
│
├── tests/
│
├── terraform/
│
├── .github/
│   └── workflows/
│       └── deploy.yml
│
├── Dockerfile
├── requirements.txt
└── README.md
```

## Learning Outcomes

- Building and deploying REST APIs.
- Working with AWS cloud infrastructure.
- Containerizing applications using Docker.
- Provisioning infrastructure using Terraform.
- Implementing CI/CD pipelines.
- Configuring AWS IAM and OIDC authentication.
- Deploying and managing applications on ECS Fargate.

## Author

Developed as a personal cloud engineering project to gain practical experience with AWS, DevOps, and Infrastructure as Code.
