# Password and Account Reset Policy

Your Acme Corp account protects company email, DeskPilot tickets, cloud repositories, and payroll systems. Follow these procedures whenever you forget your password, get locked out after failed attempts, or replace your mobile phone.

## Password Requirements

Every corporate password must be at least **14 characters long** and unique to Acme Corp. Use a passphrase of four or more random words stored in the company-approved password manager (`1Password Enterprise`). Do not reuse personal passwords, avoid keyboard patterns, and never share credentials in Slack, email, or support tickets. Passwords do not expire on a fixed timer unless our security team detects a suspected compromise.

## Self-Service Password Reset

If you remember your registered authenticator device but forgot your password:

1. Navigate to `https://sso.acme.test` and click **Can't access your account?**.
2. Enter your `@acme.test` email address and complete the multi-factor challenge on your authenticator app or hardware security key.
3. Choose a new 14+ character passphrase and confirm the reset. Active browser sessions will remain valid for up to 15 minutes before requiring the new password.

## Account Lockouts and Lost MFA Devices

Accounts automatically lock for **15 minutes** after 6 consecutive failed password attempts. Wait out the lockout timer before retrying, or contact IT if urgent production access is blocked.

If you lost your phone, wiped your authenticator app, or are locked out during onboarding, self-service reset will fail because your MFA factor cannot be verified. In that situation:

1. Open an **IT** ticket in DeskPilot (or ask your manager to submit one on your behalf if you cannot sign in).
2. Include your full name, employee ID, and a callback phone number listed in HR records.
3. An IT support agent will verify your identity over a brief video call with your manager and issue a temporary 1-hour MFA enrollment link.

After regaining access, register at least two backup methods (such as a secondary security key or printed recovery codes) to avoid future lockouts.
