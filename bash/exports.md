# Adding all the required exports here. This file contains sensitive information and needs to be removed

export AUTH0_DOMAIN="boardroomlimited.au.auth0.com"
export AUTH0_CLIENT_ID="yp3oBe1i1POAKIQXyQRA1M3RrlZTmJgd"
export AUTH0_CLIENT_SECRET="rNLSk0o-BBGrLoXK0OV-xugaXPXPfjJdvmn3AlpsyVB3yAR9teuJjT_PU4uPYs5N"

## EmployeeServe Managementclient
```bash
export AUTH0_DOMAIN="auth.dev.employeeserve.com.au"
export AUTH0_TENANT_DOMAIN="boardroomlimited-dev.au.auth0.com"
export AUTH0_CLIENT_ID="Xtd0yASzA7hSAXvcXnZdB3FzX5dt8BkH"
export AUTH0_CLIENT_SECRET="9YviFFWQ1QSr1-5uDL7bhV055U6VuMVUE-_9_FKlUH794gE_II3uf9Rqy0bV6-cZ"

AUTH0_MANAGEMENT_TOKEN=$(./get-client-token.sh --access-token) &&
  export AUTH0_MANAGEMENT_TOKEN
```

## Create Password Change Ticket
``` bash
export AUTH0_CUSTOM_DOMAIN="auth.dev.employeeserve.com.au"
export AUTH0_USER_ID="auth0|595775"
export AUTH0_CLIENT_ID="Z3Q2iuLcQPWgycewxWYNOFNDkDlBZGCX"
export AUTH0_TTL_SEC="86400"
export AUTH0_MARK_EMAIL_AS_VERIFIED="false"
export AUTH0_ORGANIZATION_ID="org_mMLnbixr1ZDdmGHV"
```


## Create MFA Enrollment Ticket
``` bash
export AUTH0_USER_ID="auth0|2117427"
export AUTH0_EMAIL="karthick.vankayala@boardroomlimited.com.au"
export AUTH0_SEND_MAIL=true
export AUTH0_EMAIL_LOCALE=en
export AUTH0_ALLOW_MULTIPLE_ENROLLMENTS=true
export AUTH0_FACTOR=webauthn-platform
```

## Lazy migration Validate
``` bash
export AUTH0_MIGRATION_KEY="572d936a88b3183ee0630537a8c0c54c"
export AUTH0_EMAIL="MWSANDERS55"
export AUTH0_PASSWORD="11111111"
```