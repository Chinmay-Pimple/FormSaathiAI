
document.addEventListener("DOMContentLoaded", () => {

    // ============================================
    // EXISTING LOGIN ELEMENTS
    // ============================================

    const loginTab = document.getElementById("loginTab");
    const signupTab = document.getElementById("signupTab");
    const tabIndicator = document.getElementById("tabIndicator");

    const headingTitle = document.getElementById("headingTitle");
    const headingDescription = document.getElementById("headingDescription");

    const messageBox = document.getElementById("messageBox");
    const authForm = document.getElementById("authForm");

    const nameGroup = document.getElementById("nameGroup");
    const fullName = document.getElementById("fullName");

    const email = document.getElementById("email");
    const password = document.getElementById("password");
    const passwordHint = document.getElementById("passwordHint");

    const confirmGroup = document.getElementById("confirmGroup");
    const confirmPassword = document.getElementById("confirmPassword");

    const forgotRow = document.getElementById("forgotRow");
    const forgotPassword = document.getElementById("forgotPassword");

    const submitButton = document.getElementById("submitButton");
    const submitText = document.getElementById("submitText");

    const switchText = document.getElementById("switchText");
    const switchButton = document.getElementById("switchButton");

    // ============================================
    // GOOGLE AND APPLE LOGIN
    // ============================================

    const googleLogin = document.getElementById("googleLogin");
    const appleLogin = document.getElementById("appleLogin");

    if (googleLogin) {
        googleLogin.addEventListener("click", event => {
            event.preventDefault();
            window.location.href = "/auth/google/login";
        });
    }

    // Apple will be connected after Google authentication works.
    if (appleLogin) {
        appleLogin.addEventListener("click", event => {
            event.preventDefault();
            showMessage("Apple Sign-In is not configured yet. We will enable it after Google Sign-In.");
        });
    }

    // ============================================
    // OTP ELEMENTS
    // ============================================

    const otpSection = document.getElementById("otpSection");
    const otpForm = document.getElementById("otpForm");
    const otpInput = document.getElementById("otpInput");
    const otpEmailText = document.getElementById("otpEmailText");

    const verifyOtpButton = document.getElementById("verifyOtpButton");
    const resendOtpButton = document.getElementById("resendOtpButton");
    const backToSignupButton = document.getElementById("backToSignupButton");

    // ============================================
    // ADDITIONAL PAGE ELEMENTS
    // ============================================

    const socialLogin = document.getElementById("socialLogin");
    const socialDivider = document.getElementById("socialDivider");
    const authTabs = document.getElementById("authTabs");
    const authFooter = document.getElementById("authFooter");

    // ============================================
    // APPLICATION STATE
    // ============================================

    let currentMode = "login";
    let isSubmitting = false;
    let otpStep = false;
    let pendingEmail = "";

    // ============================================
    // MESSAGE HANDLING
    // ============================================

    function showMessage(message, type = "error") {
        messageBox.hidden = false;
        messageBox.textContent = message;
        messageBox.className = `message-box show ${type}`;
    }

    function clearMessage() {
        messageBox.textContent = "";
        messageBox.className = "message-box";
        messageBox.hidden = true;
    }

    // ============================================
    // LOADING STATE
    // ============================================

    function setLoading(loading) {
        isSubmitting = loading;

        submitButton.disabled = loading;

        if (loading) {
            submitText.textContent =
                currentMode === "signup"
                    ? "Sending verification code..."
                    : "Signing in...";
        } else {
            submitText.textContent =
                currentMode === "signup"
                    ? "Create Account"
                    : "Sign In";
        }
    }

    // ============================================
    // LOGIN / SIGNUP MODE
    // ============================================

    function setMode(mode) {

        if (otpStep || isSubmitting) return;

        currentMode = mode;
        clearMessage();

        const isSignup = mode === "signup";

        loginTab.classList.toggle("active", !isSignup);
        signupTab.classList.toggle("active", isSignup);

        loginTab.setAttribute("aria-selected", String(!isSignup));
        signupTab.setAttribute("aria-selected", String(isSignup));

        authTabs.classList.toggle("signup-mode", isSignup);

        if (tabIndicator) {
            tabIndicator.style.transform = isSignup
                ? "translateX(100%)"
                : "translateX(0)";
        }

        nameGroup.hidden = !isSignup;
        confirmGroup.hidden = !isSignup;
        forgotRow.hidden = isSignup;
        passwordHint.hidden = !isSignup;

        fullName.required = isSignup;
        confirmPassword.required = isSignup;

        if (isSignup) {

            headingTitle.textContent = "Create your account";

            headingDescription.textContent =
                "Join FormSaathi AI and make application forms easier to understand.";

            submitText.textContent = "Create Account";

            switchText.childNodes[0].textContent =
                "Already have an account? ";

            switchButton.textContent = "Sign in";

        } else {

            headingTitle.textContent = "Welcome back";

            headingDescription.textContent =
                "Sign in to continue your FormSaathi AI journey.";

            submitText.textContent = "Sign In";

            switchText.childNodes[0].textContent =
                "Don't have an account? ";

            switchButton.textContent = "Create account";
        }

        authForm.reset();
        setLoading(false);
    }

    // ============================================
    // SWITCH LOGIN / SIGNUP
    // ============================================

    loginTab.addEventListener("click", () => {
        setMode("login");
    });

    signupTab.addEventListener("click", () => {
        setMode("signup");
    });

    switchButton.addEventListener("click", () => {
        setMode(currentMode === "login" ? "signup" : "login");
    });

    // ============================================
    // SHOW / HIDE PASSWORD
    // ============================================

    document.querySelectorAll(".password-toggle").forEach(button => {

        button.addEventListener("click", () => {

            const targetId = button.dataset.target;
            const input = document.getElementById(targetId);

            if (!input) return;

            const showPassword = input.type === "password";

            input.type = showPassword ? "text" : "password";

            button.textContent = showPassword ? "Hide" : "Show";

            button.setAttribute(
                "aria-label",
                showPassword ? "Hide password" : "Show password"
            );
        });
    });

    // ============================================
    // FORGOT PASSWORD
    // ============================================

    forgotPassword.addEventListener("click", event => {

        event.preventDefault();

        showMessage(
            "Password reset is not available yet. Please contact the administrator if you cannot access your account.",
            "error"
        );
    });

    // ============================================
    // API ERROR HANDLING
    // ============================================

    async function getErrorMessage(response) {

        try {

            const data = await response.json();

            if (typeof data.detail === "string") {
                return data.detail;
            }

            if (Array.isArray(data.detail)) {

                return data.detail
                    .map(item => item.msg || "Invalid input")
                    .join(", ");
            }

            return data.message ||
                "Something went wrong. Please try again.";

        } catch {

            return "Unable to read the server response. Please try again.";
        }
    }

    // ============================================
    // SHOW OTP SCREEN
    // ============================================

    function showOtpScreen(emailAddress) {

        otpStep = true;
        pendingEmail = emailAddress;

        clearMessage();

        authForm.hidden = true;

        socialLogin.hidden = true;
        socialDivider.hidden = true;
        authTabs.hidden = true;

        switchText.hidden = true;
        authFooter.hidden = true;

        otpSection.hidden = false;

        headingTitle.textContent = "Email verification";

        headingDescription.textContent =
            "One final step to secure your FormSaathi AI account.";

        otpEmailText.textContent = emailAddress;

        otpInput.value = "";

        otpInput.focus();
    }

    // ============================================
    // RETURN TO SIGNUP SCREEN
    // ============================================

    backToSignupButton.addEventListener("click", () => {

        otpStep = false;
        pendingEmail = "";

        otpSection.hidden = true;

        authForm.hidden = false;

        socialLogin.hidden = false;
        socialDivider.hidden = false;
        authTabs.hidden = false;

        switchText.hidden = false;
        authFooter.hidden = false;

        headingTitle.textContent = "Create your account";

        headingDescription.textContent =
            "Join FormSaathi AI and make application forms easier to understand.";

        setMode("signup");
    });

    // ============================================
    // SIGNUP / LOGIN SUBMISSION
    // ============================================

    authForm.addEventListener("submit", async event => {

        event.preventDefault();

        if (isSubmitting || otpStep) return;

        clearMessage();

        const emailValue = email.value.trim().toLowerCase();
        const passwordValue = password.value;

        if (!emailValue || !passwordValue) {

            showMessage("Please enter your email and password.");
            return;
        }

        let endpoint = "/auth/login";

        let requestData = {
            email: emailValue,
            password: passwordValue
        };

        if (currentMode === "signup") {

            const nameValue = fullName.value.trim();
            const confirmValue = confirmPassword.value;

            if (!nameValue) {

                showMessage("Please enter your full name.");
                fullName.focus();
                return;
            }

            if (nameValue.length > 100) {

                showMessage("Your name must be 100 characters or fewer.");
                fullName.focus();
                return;
            }

            if (passwordValue.length < 8) {

                showMessage("Your password must contain at least 8 characters.");
                password.focus();
                return;
            }

            if (passwordValue.length > 128) {

                showMessage("Your password must be 128 characters or fewer.");
                password.focus();
                return;
            }

            if (passwordValue !== confirmValue) {

                showMessage("Your passwords do not match.");
                confirmPassword.focus();
                return;
            }

            endpoint = "/auth/signup";

            requestData = {
                name: nameValue,
                email: emailValue,
                password: passwordValue
            };
        }

        try {

            setLoading(true);

            const response = await fetch(endpoint, {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                credentials: "same-origin",

                body: JSON.stringify(requestData)
            });

            if (!response.ok) {

                const errorMessage = await getErrorMessage(response);

                showMessage(errorMessage, "error");

                setLoading(false);
                return;
            }

            const data = await response.json();

            if (currentMode === "signup") {

                setLoading(false);

                showOtpScreen(data.email || emailValue);

                showMessage(
                    "Verification code sent! Please check your email.",
                    "success"
                );

                return;
            }

            showMessage(
                "Login successful! Redirecting...",
                "success"
            );

            window.location.href = "/app";

        } catch (error) {

            console.error("Authentication error:", error);

            showMessage(
                "Cannot connect to FormSaathi AI. Please check whether the server is running.",
                "error"
            );

            setLoading(false);
        }
    });

    // ============================================
    // ONLY ALLOW SIX DIGITS IN OTP INPUT
    // ============================================

    otpInput.addEventListener("input", () => {

        otpInput.value = otpInput.value
            .replace(/\D/g, "")
            .slice(0, 6);
    });

    // ============================================
    // VERIFY OTP
    // ============================================

    otpForm.addEventListener("submit", async event => {

        event.preventDefault();

        if (isSubmitting) return;

        clearMessage();

        const otpValue = otpInput.value.trim();

        if (!/^\d{6}$/.test(otpValue)) {

            showMessage(
                "Please enter a valid six-digit verification code."
            );

            otpInput.focus();
            return;
        }

        try {

            isSubmitting = true;

            verifyOtpButton.disabled = true;
            verifyOtpButton.textContent = "Verifying...";

            const response = await fetch("/auth/verify-otp", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                credentials: "same-origin",

                body: JSON.stringify({
                    email: pendingEmail,
                    otp: otpValue
                })
            });

            if (!response.ok) {

                const errorMessage = await getErrorMessage(response);

                showMessage(errorMessage, "error");

                return;
            }

            const data = await response.json();

            if (data.status === "success") {

                showMessage(
                    "Email verified successfully! Redirecting...",
                    "success"
                );

                window.location.href = "/app";

            } else {

                showMessage(
                    "Verification was unsuccessful. Please try again."
                );
            }

        } catch (error) {

            console.error("OTP verification error:", error);

            showMessage(
                "Unable to verify your email. Please try again."
            );

        } finally {

            isSubmitting = false;

            verifyOtpButton.disabled = false;
            verifyOtpButton.textContent = "Verify email";
        }
    });

    // ============================================
    // RESEND OTP
    // ============================================

    resendOtpButton.addEventListener("click", async () => {

        if (isSubmitting) return;

        clearMessage();

        try {

            isSubmitting = true;

            resendOtpButton.disabled = true;
            resendOtpButton.textContent = "Sending...";

            const response = await fetch("/auth/resend-otp", {

                method: "POST",

                headers: {
                    "Content-Type": "application/json"
                },

                credentials: "same-origin",

                body: JSON.stringify({
                    email: pendingEmail
                })
            });

            if (!response.ok) {

                const errorMessage = await getErrorMessage(response);

                showMessage(errorMessage, "error");

                return;
            }

            const data = await response.json();

            showMessage(
                data.message || "A new verification code has been sent.",
                "success"
            );

        } catch (error) {

            console.error("OTP resend error:", error);

            showMessage(
                "Unable to resend the verification code. Please try again."
            );

        } finally {

            isSubmitting = false;

            resendOtpButton.disabled = false;
            resendOtpButton.textContent = "Resend OTP";
        }
    });

    // ============================================
    // INITIALIZE LOGIN PAGE
    // ============================================

    setMode("login");

    // Show OAuth callback errors if present.
    const params = new URLSearchParams(window.location.search);
    const oauthError = params.get("oauth_error");

    if (oauthError) {
        showMessage(
            "Google sign-in failed. Please try again. If the problem continues, check the server terminal.",
            "error"
        );

        window.history.replaceState({}, document.title, "/login");
    }

});
