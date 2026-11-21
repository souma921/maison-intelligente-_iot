// Display current date
const dateElement = document.getElementById("current-date");
const today = new Date();

dateElement.textContent = today.toLocaleDateString("fr-FR", {
    day: "numeric",
    month: "long",
    year: "numeric"
});

// Get important HTML elements
const securityStatus = document.getElementById("security-status");
const securityDescription = document.getElementById("security-description");
const bannerStatus = document.getElementById("banner-status");
const motionStatus = document.getElementById("motion-status");
const motionNote = document.getElementById("motion-note");
const smokeStatus = document.getElementById("smoke-status");
const smokeNote = document.getElementById("smoke-note");
const temperature = document.getElementById("temperature");
const activityList = document.getElementById("activity-list");
const emptyState = document.getElementById("empty-state");
const eventCount = document.getElementById("event-count");

// Event counter
let totalEvents = 0;

// Add a new event to the history
function addEvent(title, description, icon, color) {
    if (totalEvents === 0) {
        emptyState.style.display = "none";
    }

    totalEvents++;
    eventCount.textContent = totalEvents + " events";

    const event = document.createElement("div");
    event.className = "activity-item";

    const iconBox = document.createElement("div");
    iconBox.className = "activity-icon " + color;

    const iconElement = document.createElement("i");
    iconElement.className = "bi " + icon;
    iconBox.appendChild(iconElement);

    const info = document.createElement("div");
    info.className = "activity-info";

    const heading = document.createElement("h4");
    heading.textContent = title;

    const paragraph = document.createElement("p");
    paragraph.textContent = description;

    info.appendChild(heading);
    info.appendChild(paragraph);

    const time = document.createElement("span");
    time.className = "activity-time";
    time.textContent = new Date().toLocaleTimeString("fr-FR");

    event.appendChild(iconBox);
    event.appendChild(info);
    event.appendChild(time);

    activityList.prepend(event);
}

// Update security status
function updateSecurity(isDanger, title, description) {
    const banner = document.getElementById("security-banner");

    if (isDanger) {
        securityStatus.textContent = "Attention! A threat was detected";
        securityDescription.textContent = description;
        bannerStatus.innerHTML = "<span></span> ALERT";

        banner.style.background = "linear-gradient(105deg, #3b202e, #291a2b)";
        banner.style.borderColor = "rgba(255,100,124,0.35)";
    } else {
        securityStatus.textContent = "Your home is protected";
        securityDescription.textContent = "No threats detected. Everything looks good.";
        bannerStatus.innerHTML = "<span></span> SECURE";

        banner.style.background = "linear-gradient(105deg, #142b35, #13253a 65%, #192342)";
        banner.style.borderColor = "rgba(82,229,178,0.18)";
    }
}

// 1. Simulate motion detection
function simulateMotion() {
    motionStatus.textContent = "Motion Detected";
    motionNote.textContent = "Movement detected in living room";

    updateSecurity(
        true,
        "Motion detected",
        "An unexpected movement has been detected."
    );

    addEvent(
        "Motion detected!",
        "Movement detected in the living room.",
        "bi-person-walking",
        "blue"
    );
}

// 2. Simulate smoke detection
function simulateSmoke() {
    smokeStatus.textContent = "Smoke Alert!";
    smokeNote.textContent = "Smoke detected in kitchen";

    updateSecurity(
        true,
        "Smoke detection alert",
        "The simulated smoke sensor detected smoke in the kitchen."
    );

    addEvent(
        "Smoke detected!",
        "A smoke alert was triggered in the kitchen.",
        "bi-cloud-haze2",
        "orange"
    );
}

// 3. Simulate high temperature
function simulateTemperature() {
    temperature.textContent = "45°C";

    updateSecurity(
        true,
        "High temperature detected",
        "The simulated temperature has reached 45°C."
    );

    addEvent(
        "High temperature!",
        "The simulated temperature reached 45°C.",
        "bi-thermometer-high",
        "orange"
    );
}

// 4. Reset all sensors
function resetSystem() {
    motionStatus.textContent = "No Motion";
    motionNote.textContent = "Area is clear";

    smokeStatus.textContent = "Normal";
    smokeNote.textContent = "No smoke detected";

    temperature.textContent = "24°C";

    updateSecurity(false);

    addEvent(
        "System reset",
        "All simulated sensors have been reset.",
        "bi-arrow-counterclockwise",
        "green"
    );
}