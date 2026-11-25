# Bash utilities

Run the script for your task with Bash. Check its usage and required environment variables in the script before running it. Use credentials for the intended tenant and keep their values out of Git.

| Script | Purpose |
| --- | --- |
| [get-client-token.sh](get-client-token.sh) | Request an access token using client credentials. |
| [get-token.sh](get-token.sh) | Exchange an authorization code for tokens. |
| [create-user.sh](create-user.sh) | Create a database or passwordless user. |
| [reset-password.sh](reset-password.sh) | Send a password reset email for a database user. |
| [create-password-change-ticket.sh](create-password-change-ticket.sh) | Create a password change ticket URL. |
| [create-MFA-enrollment-ticket.sh](create-MFA-enrollment-ticket.sh) | Create an MFA enrollment ticket. |
| [validate-lazy-migration.sh](validate-lazy-migration.sh) | Call the EmployeeServe lazy migration validation endpoint. |
