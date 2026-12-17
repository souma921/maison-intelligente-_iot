
document.addEventListener("DOMContentLoaded", () => {

    // ==========================================
    // 1. DISPLAY CURRENT DATE
    // ==========================================

    const dateElement = document.getElementById("current-date");

    if (dateElement) {
        const today = new Date();

        dateElement.textContent = today.toLocaleDateString("fr-FR", {
            weekday: "long",
            day: "numeric",
            month: "long",
            year: "numeric"
        });
    }


    // ==========================================
    // 2. SIDEBAR NAVIGATION
    // ==========================================

    const navLinks = document.querySelectorAll(".nav-link");

    navLinks.forEach(link => {

        link.addEventListener("click", () => {

            navLinks.forEach(item => {
                item.classList.remove("active");
            });

            link.classList.add("active");

        });

    });


    // ==========================================
    // 3. SMOOTH SCROLLING
    // ==========================================

    document.querySelectorAll('.nav-link[href^="#"]').forEach(link => {

        link.addEventListener("click", event => {

            const targetId = link.getAttribute("href");
            const target = document.querySelector(targetId);

            if (target) {
                event.preventDefault();

                target.scrollIntoView({
                    behavior: "smooth",
                    block: "start"
                });

            }

        });

    });


    // ==========================================
    // 4. SENSOR VALUE FORMATTING
    // ==========================================

    const sensorCards = document.querySelectorAll(".sensor-item");

    sensorCards.forEach(card => {

        card.setAttribute("data-loaded", "true");

    });


    // ==========================================
    // 5. CONNECTION STATUS DISPLAY
    // ==========================================

    const systemCard = document.querySelector(".system-card");

    if (systemCard) {
        systemCard.setAttribute("aria-live", "polite");
    }


    // ==========================================
    // 6. CURRENT YEAR
    // ==========================================

    const footerText = document.querySelector("footer p");

    if (footerText) {
        footerText.textContent =
            `SMART HOME © ${new Date().getFullYear()} — Intelligent Home Surveillance System`;
    }


    console.log("Smart Home Dashboard initialized successfully.");

});
