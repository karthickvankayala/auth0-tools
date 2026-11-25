# Auth0 Tools

Utilities for Auth0 authentication, user administration, and Universal Login branding. Start with the README in the folder for your task.

| Folder | What it covers |
| --- | --- |
| [bash/](bash/README.md) | Token requests, user creation, password resets, MFA enrollment tickets, and EmployeeServe lazy migration validation. |
| [manage-branding/](manage-branding/README.md) | Shared and organization-specific branding, tenant organization inventory sync, and Universal Login builds and deployments for dev, sandbox, staging, and prod. |

Use the separate `auth0-config` repository to manage organizations and their connection assignments. When rolling out branding for new organizations, deploy the organization configuration first, then follow the branding README to sync the target tenant’s organization IDs, build the template, and deploy it.

Keep credentials and tokens out of Git. The branding README explains how to set up local credentials and install dependencies. Each engineer can recreate `.venv/` and regenerate `build/` from the project inputs. Python creates `__pycache__/` automatically.
