## Interview email setup

Copy `.env.example` to `.env`, configure `DATABASE_URL`, `CLIENT_ID`, and `CLIENT_SECRET`, and generate a Fernet key for `GOOGLE_TOKEN_ENCRYPTION_KEY` using the command in the example file. Keep `.env` private and never commit real credentials.

Enable the Gmail API in the Google Cloud project and configure the OAuth consent screen to include the `https://www.googleapis.com/auth/gmail.send` scope. For an external app in testing mode, add each HR account as a test user. HR users must sign in again and grant Gmail send access before sending interview invitations. The app encrypts OAuth refresh tokens at rest; keep the encryption key stable and back it up securely.

Apply database changes from the `backend` directory with:

```sh
alembic upgrade head
```

Interview invitations are sent through the Gmail API as the signed-in HR user's Google account. The event and the application's `Accepted` status are saved only after Gmail accepts the message.
