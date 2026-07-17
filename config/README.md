# GrowthSphere Configuration

GrowthSphere loads local application configuration from environment variables.

## Local configuration

The repository contains:

- `.env.example` — safe configuration template
- `.env` — local configuration that must not be committed

To create the local file:

```powershell
Copy-Item ".env.example" ".env"