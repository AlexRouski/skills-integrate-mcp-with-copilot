"""
High School Management System API

A super simple FastAPI application that allows students to view and sign up
for extracurricular activities at Mergington High School.
"""

import hashlib
import hmac
import os
import re
import secrets
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Mergington High School API",
              description="API for viewing and signing up for extracurricular activities")

# Mount the static files directory
current_dir = Path(__file__).parent
app.mount("/static", StaticFiles(directory=os.path.join(Path(__file__).parent,
          "static")), name="static")

# In-memory activity database
activities = {
    "Chess Club": {
        "description": "Learn strategies and compete in chess tournaments",
        "schedule": "Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 12,
        "participants": ["michael@mergington.edu", "daniel@mergington.edu"]
    },
    "Programming Class": {
        "description": "Learn programming fundamentals and build software projects",
        "schedule": "Tuesdays and Thursdays, 3:30 PM - 4:30 PM",
        "max_participants": 20,
        "participants": ["emma@mergington.edu", "sophia@mergington.edu"]
    },
    "Gym Class": {
        "description": "Physical education and sports activities",
        "schedule": "Mondays, Wednesdays, Fridays, 2:00 PM - 3:00 PM",
        "max_participants": 30,
        "participants": ["john@mergington.edu", "olivia@mergington.edu"]
    },
    "Soccer Team": {
        "description": "Join the school soccer team and compete in matches",
        "schedule": "Tuesdays and Thursdays, 4:00 PM - 5:30 PM",
        "max_participants": 22,
        "participants": ["liam@mergington.edu", "noah@mergington.edu"]
    },
    "Basketball Team": {
        "description": "Practice and play basketball with the school team",
        "schedule": "Wednesdays and Fridays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["ava@mergington.edu", "mia@mergington.edu"]
    },
    "Art Club": {
        "description": "Explore your creativity through painting and drawing",
        "schedule": "Thursdays, 3:30 PM - 5:00 PM",
        "max_participants": 15,
        "participants": ["amelia@mergington.edu", "harper@mergington.edu"]
    },
    "Drama Club": {
        "description": "Act, direct, and produce plays and performances",
        "schedule": "Mondays and Wednesdays, 4:00 PM - 5:30 PM",
        "max_participants": 20,
        "participants": ["ella@mergington.edu", "scarlett@mergington.edu"]
    },
    "Math Club": {
        "description": "Solve challenging problems and participate in math competitions",
        "schedule": "Tuesdays, 3:30 PM - 4:30 PM",
        "max_participants": 10,
        "participants": ["james@mergington.edu", "benjamin@mergington.edu"]
    },
    "Debate Team": {
        "description": "Develop public speaking and argumentation skills",
        "schedule": "Fridays, 4:00 PM - 5:30 PM",
        "max_participants": 12,
        "participants": ["charlotte@mergington.edu", "henry@mergington.edu"]
    }
}

PASSWORD_HASH_ITERATIONS = 310_000
SESSION_COOKIE = "mergington_session"
SESSION_MAX_AGE = 12 * 60 * 60
EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass
class UserAccount:
    email: str
    role: Literal["participant", "organizer"]
    password_salt: bytes
    password_hash: bytes


users: dict[str, UserAccount] = {}
sessions: dict[str, str] = {}
activity_owners: dict[str, str] = {}


class AccountCredentials(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class SignupRequest(AccountCredentials):
    role: Literal["participant", "organizer"]
    organizer_code: str | None = Field(default=None, max_length=128)


class ActivityDetails(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(min_length=1, max_length=1000)
    schedule: str = Field(min_length=1, max_length=200)
    max_participants: int = Field(gt=0, le=500)


class ActivityUpdate(BaseModel):
    description: str | None = Field(default=None, min_length=1, max_length=1000)
    schedule: str | None = Field(default=None, min_length=1, max_length=200)
    max_participants: int | None = Field(default=None, gt=0, le=500)


def normalize_email(email: str) -> str:
    normalized = email.strip().lower()
    if not EMAIL_PATTERN.fullmatch(normalized):
        raise HTTPException(status_code=400, detail="A valid email address is required")
    return normalized


def hash_password(password: str, salt: bytes) -> bytes:
    return hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_HASH_ITERATIONS
    )


def create_session(user: UserAccount, request: Request, response: Response) -> None:
    session_id = secrets.token_urlsafe(32)
    sessions[session_id] = user.email
    response.set_cookie(
        SESSION_COOKIE,
        session_id,
        max_age=SESSION_MAX_AGE,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="strict",
        path="/",
    )


def get_current_user(request: Request) -> UserAccount | None:
    session_id = request.cookies.get(SESSION_COOKIE)
    email = sessions.get(session_id) if session_id else None
    return users.get(email) if email else None


def require_user(request: Request) -> UserAccount:
    user = get_current_user(request)
    if user is None:
        raise HTTPException(status_code=401, detail="Please sign in")
    return user


def require_participant(user: UserAccount = Depends(require_user)) -> UserAccount:
    if user.role != "participant":
        raise HTTPException(
            status_code=403, detail="Only participant accounts can manage registrations"
        )
    return user


def require_organizer(user: UserAccount = Depends(require_user)) -> UserAccount:
    if user.role != "organizer":
        raise HTTPException(
            status_code=403, detail="Only organizer accounts can manage activities"
        )
    return user


@app.get("/")
def root():
    return RedirectResponse(url="/static/index.html")


@app.post("/auth/signup", status_code=201)
def signup(
    account: SignupRequest, request: Request, response: Response
):
    email = normalize_email(account.email)
    if email in users:
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    if account.role == "organizer":
        configured_code = os.getenv("ORGANIZER_SIGNUP_CODE")
        if (
            not configured_code
            or not account.organizer_code
            or not hmac.compare_digest(account.organizer_code, configured_code)
        ):
            raise HTTPException(
                status_code=403,
                detail="Organizer sign-up is not enabled or the access code is invalid",
            )

    salt = secrets.token_bytes(16)
    user = UserAccount(
        email=email,
        role=account.role,
        password_salt=salt,
        password_hash=hash_password(account.password, salt),
    )
    users[email] = user
    create_session(user, request, response)
    return {"email": user.email, "role": user.role}


@app.post("/auth/login")
def login(
    account: AccountCredentials, request: Request, response: Response
):
    email = normalize_email(account.email)
    user = users.get(email)
    if user is None or not hmac.compare_digest(
        hash_password(account.password, user.password_salt), user.password_hash
    ):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    create_session(user, request, response)
    return {"email": user.email, "role": user.role}


@app.post("/auth/logout")
def logout(request: Request, response: Response):
    session_id = request.cookies.get(SESSION_COOKIE)
    if session_id:
        sessions.pop(session_id, None)
    response.delete_cookie(
        SESSION_COOKIE,
        httponly=True,
        secure=request.url.scheme == "https",
        samesite="strict",
        path="/",
    )
    return {"message": "Signed out"}


@app.get("/auth/me")
def get_account(request: Request):
    user = get_current_user(request)
    if user is None:
        return {"user": None}
    return {"user": {"email": user.email, "role": user.role}}


@app.get("/activities")
def get_activities(request: Request):
    user = get_current_user(request)
    return {
        name: {
            **activity,
            "owned_by_current_user": bool(
                user and activity_owners.get(name) == user.email
            ),
        }
        for name, activity in activities.items()
    }


@app.post("/activities", status_code=201)
def create_activity(
    details: ActivityDetails, user: UserAccount = Depends(require_organizer)
):
    name = details.name.strip()
    if not name:
        raise HTTPException(status_code=400, detail="Activity name cannot be empty")
    if name in activities:
        raise HTTPException(status_code=409, detail="An activity with this name already exists")
    description = details.description.strip()
    schedule = details.schedule.strip()
    if not description or not schedule:
        raise HTTPException(
            status_code=400, detail="Description and schedule cannot be empty"
        )

    activities[name] = {
        "description": description,
        "schedule": schedule,
        "max_participants": details.max_participants,
        "participants": [],
    }
    activity_owners[name] = user.email
    return {"message": f"Created {name}"}


@app.patch("/activities/{activity_name}")
def update_activity(
    activity_name: str,
    details: ActivityUpdate,
    user: UserAccount = Depends(require_organizer),
):
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")
    if activity_owners.get(activity_name) != user.email:
        raise HTTPException(
            status_code=403, detail="You can only edit activities you created"
        )

    updates = details.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(status_code=400, detail="Provide at least one field to update")
    if any(value is None for value in updates.values()):
        raise HTTPException(status_code=400, detail="Activity fields cannot be null")
    updates = {
        key: value.strip() if isinstance(value, str) else value
        for key, value in updates.items()
    }
    if any(not value for value in updates.values() if isinstance(value, str)):
        raise HTTPException(status_code=400, detail="Activity fields cannot be empty")
    if (
        "max_participants" in updates
        and updates["max_participants"] < len(activities[activity_name]["participants"])
    ):
        raise HTTPException(
            status_code=400,
            detail="Capacity cannot be lower than the current participant count",
        )

    activities[activity_name].update(updates)
    return {"message": f"Updated {activity_name}"}


@app.post("/activities/{activity_name}/signup")
def signup_for_activity(
    activity_name: str,
    email: str,
    user: UserAccount = Depends(require_participant),
):
    """Sign up the authenticated participant for an activity."""
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")
    if normalize_email(email) != user.email:
        raise HTTPException(status_code=403, detail="You can only sign yourself up")

    activity = activities[activity_name]
    if user.email in activity["participants"]:
        raise HTTPException(status_code=400, detail="Student is already signed up")
    if len(activity["participants"]) >= activity["max_participants"]:
        raise HTTPException(status_code=400, detail="This activity is full")

    activity["participants"].append(user.email)
    return {"message": f"Signed up {user.email} for {activity_name}"}


@app.delete("/activities/{activity_name}/unregister")
def unregister_from_activity(
    activity_name: str,
    email: str,
    user: UserAccount = Depends(require_participant),
):
    """Unregister the authenticated participant from an activity."""
    if activity_name not in activities:
        raise HTTPException(status_code=404, detail="Activity not found")
    if normalize_email(email) != user.email:
        raise HTTPException(status_code=403, detail="You can only unregister yourself")

    activity = activities[activity_name]
    if user.email not in activity["participants"]:
        raise HTTPException(
            status_code=400,
            detail="Student is not signed up for this activity"
        )

    activity["participants"].remove(user.email)
    return {"message": f"Unregistered {user.email} from {activity_name}"}
