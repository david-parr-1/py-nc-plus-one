# Portfolio Project: NC Plus One

NC Plus One is a portfolio project for managing events, venues, user accounts and
event RSVPs. It is a Python REST API backed by PostgreSQL, with JWT-based
authentication, an automated test suite and Terraform configuration for an AWS
deployment.

The project has grown from its original database and seeding exercises into an
API and deployment project. The original task lists are in
[`portfolio_nc_plus_one.md`](./portfolio_nc_plus_one.md) and
[`Portfolio - nc-plus-one - Deployment.md`](./Portfolio%20-%20nc-plus-one%20-%20Deployment.md).

## Features

- FastAPI endpoints for events, RSVPs, attendees and organiser statistics
- PostgreSQL schema and JSON-based sample data seeding
- User registration and login, hashed passwords and bearer-token authorization
- Pytest tests using temporary PostgreSQL containers and mocked AWS services
- Terraform for EC2, RDS PostgreSQL, IAM, Parameter Store, Secrets Manager and
  CloudWatch logging
- GitHub Actions for tests and Terraform validation, with manually dispatched
  AWS apply, destroy and application-deployment jobs

## API

The API listens on port `8000`. FastAPI's interactive documentation is available
at `/docs` when the service is running.

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/healthcheck` | Liveness check; does not query the database |
| `GET` | `/api/events` | List events |
| `GET` | `/api/events/{event_id}` | Get an event |
| `POST` | `/api/auth/register` | Register a user |
| `POST` | `/api/auth/login` | Log in and receive a bearer token |
| `POST` | `/api/events` | Create an event (authenticated) |
| `PATCH` | `/api/events/{event_id}` | Update an event (event organiser) |
| `POST` | `/api/events/{event_id}/rsvp` | RSVP to an event (authenticated) |
| `DELETE` | `/api/events/{event_id}/rsvp/me` | Remove your RSVP (authenticated) |
| `GET` | `/api/events/{event_id}/attendees` | List attendees (event organiser) |
| `GET` | `/api/user/me/events` | List your RSVP'd events (authenticated) |
| `GET` | `/api/organisers/{organiser_id}/stats` | Get organiser statistics |

Protected endpoints expect an `Authorization: Bearer <token>` header. Request
validation errors are returned with status `400`.

Event creation rejects unknown venue IDs and requires `ends_at` to be later than
`starts_at`. The user-events endpoint uses the RSVP's timestamp as `rsvp_date`
and ranks RSVPs by event start time; organiser statistics calculate average
attendance across all of an organiser's events.

## Local development

### Prerequisites

- Python 3.14 (the version used by CI)
- Docker Engine and Docker Compose for the local database and test suite
- Git

From the repository root, create and activate a virtual environment and install
the pinned dependencies:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Create a `.env` file in the project root. It is ignored by Git. For the provided
Compose PostgreSQL service, use the following as a starting point and replace
the example credentials and JWT secret:

```dotenv
DB_HOST=127.0.0.1
DB_PORT=5433
DB_NAME=nc_plus_one
DB_USERNAME=nc_plus_one_user
DB_PASSWORD=replace-with-a-local-password

JWT_SECRET=replace-with-a-long-random-secret
JWT_EXPIRY_MINUTES=60
JWT_ALGORITHM=HS256
LOGGING_LEVEL=INFO
AWS_REGION=eu-west-2
```

Start PostgreSQL. Compose reads `DB_NAME`, `DB_USERNAME` and `DB_PASSWORD` from
the same `.env` file and publishes PostgreSQL on host port `5433`:

```bash
docker compose up -d postgres_dev
```

The container creates the database on first start. The schema and sample data
are created by the seed script:

```bash
python db/seed_database.py
```

**Seeding drops and recreates the `users`, `venues`, `events` and `rsvps`
tables.** Do not run it against a database whose existing data you need to keep.

Run the API from the repository root:

```bash
uvicorn main:app --reload
```

Check `http://127.0.0.1:8000/api/healthcheck` or open
`http://127.0.0.1:8000/docs`.

### Configuration

The application loads a root `.env` file when present. In AWS, values not set in
the process environment are retrieved from Systems Manager Parameter Store using
the configured prefix; the database password is read from Secrets Manager.

| Variable | Use |
| --- | --- |
| `DB_HOST` | PostgreSQL host; otherwise read from SSM parameter `DB_HOST` |
| `DB_PORT` | PostgreSQL port; otherwise read from SSM parameter `DB_PORT` |
| `DB_NAME` | Database name; otherwise read from SSM parameter `DB_NAME` |
| `DB_USERNAME` | Database user; otherwise read from SSM parameter `DB_USERNAME` |
| `DB_PASSWORD` | Local database password; on AWS, normally omitted in favor of Secrets Manager |
| `DB_SECRET_ARN` | Used to retrieve the RDS password when `DB_PASSWORD` is unset or empty; if not set directly, read from the matching SSM parameter |
| `JWT_SECRET` | JWT signing secret; otherwise read from SSM parameter `JWT_SECRET` |
| `JWT_EXPIRY_MINUTES` | Token lifetime in minutes; otherwise read from SSM |
| `JWT_ALGORITHM` | JWT signing algorithm; otherwise read from SSM |
| `AWS_REGION` | AWS SDK region; defaults to `eu-west-2` |
| `SSM_PARAMETER_PREFIX` | SSM path prefix; defaults to `/nc-plus-one` |
| `LOGGING_LEVEL` | Python log level; defaults to `INFO` |
| `PYTHONPATH` | Set by the EC2 service to the application directory; not normally needed locally |

For local development, set the database and JWT values directly in `.env` as
shown above. `DB_PASSWORD` takes precedence, so a local password is used without
looking up `DB_SECRET_ARN`. For AWS access from a developer machine, use the AWS
SDK's normal credential chain (for example, an AWS CLI profile) and set the
appropriate `SSM_PARAMETER_PREFIX`. The EC2 instance uses its IAM role instead
of static AWS credentials.

## Tests and code checks

The test fixtures start a disposable PostgreSQL 16 container using
Testcontainers. Docker must be running; tests do not use the development
database configured in `.env`.

```bash
python -m pytest -v
ruff check .
ruff format --check .
bandit -ll -r main.py auth/ db/ src/ terraform/ tests/ --skip B101
```

The GitHub Actions workflow runs on pushes and pull requests targeting `main`
or `staging`. It sets up Python 3.14, installs `requirements.txt`, runs Ruff,
Bandit and pytest, and validates Terraform. The workflow also supports manual
Terraform apply and destroy operations and application deployment; see
[AWS deployment](#aws-deployment).

## AWS deployment

### Current infrastructure

The Terraform configuration is in [`terraform/`](./terraform/). It currently
describes:

- An Ubuntu Server 24.04 LTS AMD64 EC2 instance (`t3.micro`) running the API on
  port `8000`
- A PostgreSQL 16 RDS instance (`db.t4g.micro`, 20 GB `gp2` storage), encrypted
  and not publicly accessible; RDS manages the master password in Secrets
  Manager
- Security groups allowing public HTTP access to port `8000` and PostgreSQL
  access from the EC2 security group
- An EC2 instance profile for Parameter Store, Secrets Manager, Systems Manager
  Session Manager and CloudWatch
- A CloudWatch log group with 30-day retention; the CloudWatch agent ships the
  application log
- An EC2 startup script that installs dependencies, seeds the database and
  starts FastAPI as a systemd service
- The JWT secret is stored in SSM as a `SecureString`

The database has no final snapshot configured when Terraform destroys it.
Destroying the stack therefore deletes its database data.

### Prerequisites and backend setup

You need an AWS account, AWS CLI credentials with the required infrastructure
permissions, and Terraform. The configured AWS region is `eu-west-2`.

Terraform's S3 backend bucket must exist before `terraform init`. The bucket name
is currently set in `terraform/provider.tf`; for a new AWS account, create a
private S3 bucket first, then update the backend `bucket` value to that bucket.
Use S3 protections appropriate for state (including encryption, versioning and
blocking public access). Keep the state bucket and state file private: Terraform
state can contain sensitive configuration values.

The EC2 instance uses Systems Manager Session Manager rather than a Terraform-
configured SSH security group or EC2 key pair. Ensure the target AWS account
provides Session Manager access to the instance role and user.

### Configure and apply Terraform

Terraform requires values for `environment`, `jwt_secret`,
`jwt_expiry_minutes`, `jwt_algorithm` and `logging_level`. `environment` must
be `staging` or `production`. Supply the JWT secret securely; although the
variable is marked sensitive, Terraform state and the SSM parameter contain
that value.

From the Terraform directory, configure the required variables using a local
ignored `terraform.tfvars` file or environment variables such as `TF_VAR_*`.
Do not commit credentials or secrets.

```bash
cd terraform
terraform init
terraform fmt -check
terraform validate
terraform plan
terraform apply
```

Review the plan before applying. The instance's public IPv4 address can be
found in the EC2 console; this configuration does not currently declare
Terraform output values. The API is served at
`http://<ec2-public-ip>:8000/`; the liveness endpoint is
`http://<ec2-public-ip>:8000/api/healthcheck`.

### GitHub Actions deployment

The workflow does **not** deploy automatically on every merge. To apply or
destroy infrastructure, use the workflow's **Run workflow** action and select
`apply` or `destroy` and the `staging` or `production` environment. An apply
runs CI and Terraform validation/plan before Terraform apply, then updates the
application over Systems Manager after the checks and apply succeed.

This workflow uses GitHub OIDC to assume AWS roles. Configure the GitHub
environments and the AWS trust/permission policies, plus the workflow
environment variables `AWS_PLAN_ROLE_ARN`, `AWS_DEPLOY_ROLE_ARN`,
`AWS_CODE_DEPLOY_ROLE_ARN`, `TF_STATE_KEY`, `TF_JWT_EXPIRY_MINUTES`,
`TF_JWT_ALGORITHM` and `TF_LOGGING_LEVEL`, and the secret `TF_JWT_SECRET`.
The state key should be set for the selected environment. The workflow's
Terraform backend bucket is still the bucket configured in `terraform/provider.tf`.

### Database seeding and redeployment

The EC2 user-data script seeds the RDS database during initial instance setup.
To reseed later, connect to the instance with Systems Manager Session Manager,
then run the script as the `ubuntu` user. Select the matching environment's SSM
prefix; for example:

```bash
cd /home/ubuntu/py-nc-plus-one
SSM_PARAMETER_PREFIX=/nc-plus-one/staging AWS_REGION=eu-west-2 \
  .venv/bin/python db/seed_database.py
```

Use `/nc-plus-one` for production. The seed script replaces the database tables
and data, so only run it when a reset is intended. To verify the API is returning
database data, request `/api/events` from the deployed instance.

To remove the AWS resources and stop ongoing infrastructure charges, run
`terraform destroy` from the same initialized Terraform workspace. This deletes
the RDS data as configured above. The S3 backend bucket is not managed by this
Terraform configuration and remains in place.

## Project layout

```text
auth/       Password hashing, JWT creation and bearer-token validation
db/         Database configuration, connections, schema and seed script/data
src/        Logging configuration and AWS Parameter Store/Secrets Manager helpers
terraform/  AWS provider, infrastructure, IAM policies and EC2 startup script
tests/      API, authentication, database-seeding and utility tests
main.py     FastAPI application and API endpoints
```
