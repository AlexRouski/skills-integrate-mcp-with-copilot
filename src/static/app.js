document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const activitySelect = document.getElementById("activity");
  const signupForm = document.getElementById("signup-form");
  const signupHelp = document.getElementById("signup-help");
  const messageDiv = document.getElementById("message");
  const accountStatus = document.getElementById("account-status");
  const authForm = document.getElementById("auth-form");
  const authModeToggle = document.getElementById("auth-mode-toggle");
  const authMessage = document.getElementById("auth-message");
  const accountRole = document.getElementById("account-role");
  const roleGroup = document.getElementById("role-group");
  const organizerCodeGroup = document.getElementById("organizer-code-group");
  const logoutButton = document.getElementById("logout-button");
  const activityForm = document.getElementById("activity-form");
  const activityMessage = document.getElementById("activity-message");
  const activityName = document.getElementById("activity-name");
  const activityDescription = document.getElementById("activity-description");
  const activitySchedule = document.getElementById("activity-schedule");
  const activityCapacity = document.getElementById("activity-capacity");
  const activitySubmit = document.getElementById("activity-submit");
  const cancelEditButton = document.getElementById("cancel-edit");

  let currentUser = null;
  let authMode = "signup";
  let editingActivity = null;
  let activitiesByName = {};

  function makeElement(tagName, className, text) {
    const element = document.createElement(tagName);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
  }

  function showMessage(element, text, type = "error") {
    element.textContent = text;
    element.className = `message ${type}`;
    element.classList.remove("hidden");
  }

  async function responseError(response) {
    try {
      const result = await response.json();
      if (typeof result.detail === "string") return result.detail;
      if (Array.isArray(result.detail)) {
        return result.detail.map((error) => error.msg).join(", ");
      }
    } catch (error) {
      console.error("Could not read the error response:", error);
    }
    return "The request could not be completed.";
  }

  function updateAuthForm() {
    const isSignup = authMode === "signup";
    const organizerSignup = isSignup && accountRole.value === "organizer";
    roleGroup.classList.toggle("hidden", !isSignup);
    organizerCodeGroup.classList.toggle("hidden", !organizerSignup);
    document.getElementById("organizer-code").required = organizerSignup;
    document.getElementById("account-password").autocomplete = isSignup
      ? "new-password"
      : "current-password";
    document.getElementById("auth-submit").textContent = isSignup
      ? "Create Account"
      : "Sign In";
    authModeToggle.textContent = isSignup
      ? "Already have an account? Sign in"
      : "Need an account? Sign up";
  }

  function renderAccount() {
    const signedIn = currentUser !== null;
    authForm.classList.toggle("hidden", signedIn);
    authModeToggle.classList.toggle("hidden", signedIn);
    logoutButton.classList.toggle("hidden", !signedIn);
    signupForm.classList.toggle(
      "hidden",
      !signedIn || currentUser.role !== "participant"
    );
    signupHelp.classList.toggle(
      "hidden",
      signedIn && currentUser.role === "participant"
    );
    activityForm.classList.toggle(
      "hidden",
      !signedIn || currentUser.role !== "organizer"
    );

    if (signedIn) {
      accountStatus.textContent = `Signed in as ${currentUser.email} (${currentUser.role})`;
      if (currentUser.role === "participant") {
        document.getElementById("email").value = currentUser.email;
      } else {
        document.getElementById("email").value = "";
      }
    } else {
      accountStatus.textContent =
        "Sign in or create an account. Visitors can browse activities without an account.";
    }
    updateAuthForm();
    renderActivities();
  }

  function renderActivities() {
    activitiesList.replaceChildren();
    activitySelect.replaceChildren(
      makeElement("option", "", "-- Select an activity --")
    );
    activitySelect.options[0].value = "";

    Object.entries(activitiesByName).forEach(([name, details]) => {
      const activityCard = makeElement("article", "activity-card");
      activityCard.appendChild(makeElement("h4", "", name));
      activityCard.appendChild(makeElement("p", "", details.description));
      activityCard.appendChild(
        makeElement("p", "", `Schedule: ${details.schedule}`)
      );
      activityCard.appendChild(
        makeElement(
          "p",
          "",
          `Availability: ${details.max_participants - details.participants.length} spots left`
        )
      );

      const participantsContainer = makeElement(
        "div",
        "participants-container"
      );
      if (details.participants.length > 0) {
        const participantsSection = makeElement("div", "participants-section");
        participantsSection.appendChild(makeElement("h5", "", "Participants:"));
        const participantsList = makeElement("ul", "participants-list");
        details.participants.forEach((email) => {
          const item = makeElement("li");
          item.appendChild(makeElement("span", "participant-email", email));
          if (
            currentUser?.role === "participant" &&
            currentUser.email === email
          ) {
            const unregisterButton = makeElement(
              "button",
              "delete-btn",
              "Unregister"
            );
            unregisterButton.type = "button";
            unregisterButton.dataset.activity = name;
            item.appendChild(unregisterButton);
          }
          participantsList.appendChild(item);
        });
        participantsSection.appendChild(participantsList);
        participantsContainer.appendChild(participantsSection);
      } else {
        participantsContainer.appendChild(
          makeElement("p", "", "No participants yet")
        );
      }
      activityCard.appendChild(participantsContainer);

      if (currentUser?.role === "organizer" && details.owned_by_current_user) {
        const editButton = makeElement("button", "edit-btn", "Edit Activity");
        editButton.type = "button";
        editButton.dataset.activity = name;
        activityCard.appendChild(editButton);
      }
      activitiesList.appendChild(activityCard);

      const option = makeElement("option", "", name);
      option.value = name;
      activitySelect.appendChild(option);
    });
  }

  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      if (!response.ok) throw new Error(await responseError(response));
      activitiesByName = await response.json();
      renderActivities();
    } catch (error) {
      activitiesList.replaceChildren(
        makeElement(
          "p",
          "error",
          `Failed to load activities: ${error.message}`
        )
      );
      console.error("Error fetching activities:", error);
    }
  }

  async function handleUnregister(button) {
    const activity = button.dataset.activity;
    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(activity)}/unregister?email=${encodeURIComponent(currentUser.email)}`,
        { method: "DELETE" }
      );
      if (!response.ok) throw new Error(await responseError(response));

      const result = await response.json();
      showMessage(messageDiv, result.message, "success");
      await fetchActivities();
    } catch (error) {
      showMessage(messageDiv, error.message);
      console.error("Error unregistering:", error);
    }
  }

  activitiesList.addEventListener("click", async (event) => {
    const button = event.target.closest("button");
    if (!button) return;

    if (button.classList.contains("delete-btn")) {
      await handleUnregister(button);
      return;
    }

    if (button.classList.contains("edit-btn")) {
      const name = button.dataset.activity;
      const details = activitiesByName[name];
      editingActivity = name;
      activityName.value = name;
      activityName.disabled = true;
      activityDescription.value = details.description;
      activitySchedule.value = details.schedule;
      activityCapacity.value = details.max_participants;
      activitySubmit.textContent = "Save Changes";
      cancelEditButton.classList.remove("hidden");
      activityForm.scrollIntoView({ behavior: "smooth", block: "center" });
    }
  });

  signupForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const activity = activitySelect.value;

    try {
      const response = await fetch(
        `/activities/${encodeURIComponent(activity)}/signup?email=${encodeURIComponent(currentUser.email)}`,
        { method: "POST" }
      );
      if (!response.ok) throw new Error(await responseError(response));

      const result = await response.json();
      showMessage(messageDiv, result.message, "success");
      await fetchActivities();
    } catch (error) {
      showMessage(messageDiv, error.message);
      console.error("Error signing up:", error);
    }
  });

  authForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const isSignup = authMode === "signup";
    const account = {
      email: document.getElementById("account-email").value,
      password: document.getElementById("account-password").value,
    };
    if (isSignup) {
      account.role = accountRole.value;
      if (account.role === "organizer") {
        account.organizer_code =
          document.getElementById("organizer-code").value;
      }
    }

    try {
      const response = await fetch(isSignup ? "/auth/signup" : "/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(account),
      });
      if (!response.ok) throw new Error(await responseError(response));

      const result = await response.json();
      currentUser = { email: result.email, role: result.role };
      authForm.reset();
      showMessage(authMessage, "You are signed in.", "success");
      renderAccount();
      await fetchActivities();
    } catch (error) {
      showMessage(authMessage, error.message);
      console.error("Error signing in:", error);
    }
  });

  authModeToggle.addEventListener("click", () => {
    authMode = authMode === "signup" ? "login" : "signup";
    updateAuthForm();
    authMessage.classList.add("hidden");
  });

  accountRole.addEventListener("change", updateAuthForm);

  logoutButton.addEventListener("click", async () => {
    try {
      const response = await fetch("/auth/logout", { method: "POST" });
      if (!response.ok) throw new Error(await responseError(response));
      currentUser = null;
      resetActivityForm();
      showMessage(authMessage, "You are signed out.", "success");
      renderAccount();
    } catch (error) {
      showMessage(authMessage, error.message);
      console.error("Error signing out:", error);
    }
  });

  function resetActivityForm() {
    editingActivity = null;
    activityForm.reset();
    activityName.disabled = false;
    activitySubmit.textContent = "Create Activity";
    cancelEditButton.classList.add("hidden");
  }

  cancelEditButton.addEventListener("click", resetActivityForm);

  activityForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const details = {
      name: activityName.value,
      description: activityDescription.value,
      schedule: activitySchedule.value,
      max_participants: Number(activityCapacity.value),
    };
    const isEditing = editingActivity !== null;
    if (isEditing) {
      delete details.name;
    }

    try {
      const response = await fetch(
        isEditing
          ? `/activities/${encodeURIComponent(editingActivity)}`
          : "/activities",
        {
          method: isEditing ? "PATCH" : "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(details),
        }
      );
      if (!response.ok) throw new Error(await responseError(response));

      const result = await response.json();
      showMessage(activityMessage, result.message, "success");
      resetActivityForm();
      await fetchActivities();
    } catch (error) {
      showMessage(activityMessage, error.message);
      console.error("Error saving activity:", error);
    }
  });

  async function initialize() {
    try {
      const response = await fetch("/auth/me");
      if (!response.ok) throw new Error(await responseError(response));
      const result = await response.json();
      currentUser = result.user;
    } catch (error) {
      accountStatus.textContent = "Could not load account status.";
      console.error("Error loading account:", error);
    }
    renderAccount();
    await fetchActivities();
  }

  initialize();
});
