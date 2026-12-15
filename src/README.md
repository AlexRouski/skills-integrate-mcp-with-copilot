# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for an account as a participant or organizer
- Sign in and out using an HTTP-only session cookie
- Browse activities without signing in
- Sign up for and unregister from activities as the signed-in participant
- Create and edit activities as their owning organizer

## Getting Started

1. Install the dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Set an organizer signup code so only authorized people can create organizer
   accounts:

   ```
   export ORGANIZER_SIGNUP_CODE="choose-a-private-code"
   ```

   Participants can create accounts without this setting. Organizer sign-up is
   disabled unless the code is configured.

3. Run the application from the repository root:

   ```
   uvicorn app:app --app-dir src --reload
   ```

4. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                  | Description                                                       |
| ------ | ----------------------------------------- | ----------------------------------------------------------------- |
| POST   | `/auth/signup`                            | Create a participant or code-authorized organizer account         |
| POST   | `/auth/login`                             | Sign in and receive an HTTP-only session cookie                   |
| POST   | `/auth/logout`                            | Sign out and invalidate the current session                       |
| GET    | `/auth/me`                                | Get the current account, if signed in                             |
| GET    | `/activities`                             | List activities and participant rosters                           |
| POST   | `/activities`                             | Create an activity as an organizer                                |
| PATCH  | `/activities/{activity_name}`             | Edit an activity owned by the signed-in organizer                 |
| POST   | `/activities/{activity_name}/signup`      | Sign up the authenticated participant (email query parameter)     |
| DELETE | `/activities/{activity_name}/unregister`  | Unregister the authenticated participant (email query parameter)  |

## Account and data notes

- Passwords are stored as salted PBKDF2 hashes; the browser receives only an
  HTTP-only, SameSite session cookie.
- Organizer registration requires the `ORGANIZER_SIGNUP_CODE` environment
  variable and the matching code. Never commit the code to the repository.
- Accounts, sessions, activities, and ownership are currently held in memory
  and are lost when the server restarts. Database persistence is not included.
- Use HTTPS and a production-ready identity and persistence system before
  deploying this example for real users.

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Accounts** - Identified by normalized email and assigned a participant
   or organizer role. Organizer-created activities are linked to their owner.

All data is stored in memory, which means it will be reset when the server
restarts.
