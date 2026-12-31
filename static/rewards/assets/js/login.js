
document.addEventListener('DOMContentLoaded', () => {
    const mobileSection = document.getElementById('mobile-section');
    const otpSection = document.getElementById('otp-section');
    const sendOtpBtn = document.getElementById('send-otp-btn');
    const verifyOtpBtn = document.getElementById('verify-otp-btn');
    const changeNumberBtn = document.getElementById('change-number-btn');
    const resendOtpBtn = document.getElementById('resend-otp-btn');
    const resendTimerEl = document.getElementById('resend-timer');
    const mobileInput = document.getElementById('mobile');
    const messageArea = document.getElementById('message-area');
    const otpContainer = document.getElementById('otp-inputs');
    const otpInputs = document.querySelectorAll('.otp-digit');
    const maskedMobile = document.getElementById('masked-mobile');

    const RESEND_SECONDS = 30;
    let resendInterval = null;

    function getCookie(name) {
        const cookies = document.cookie ? document.cookie.split(';') : [];

        for (const cookie of cookies) {
            const trimmedCookie = cookie.trim();

            if (trimmedCookie.startsWith(`${name}=`)) {
                return decodeURIComponent(
                    trimmedCookie.substring(name.length + 1)
                );
            }
        }

        return null;
    }

    function showMessage(text, type = 'info') {
        messageArea.innerHTML = '';

        if (!text) return;

        const box = document.createElement('div');
        box.className = `message ${type}`;
        box.textContent = text;

        messageArea.appendChild(box);
    }

    function maskMobile(num) {
        if (!num || num.length < 4) {
            return num || '';
        }

        return `${num.slice(0, 2)}******${num.slice(-2)}`;
    }

    function startResendTimer() {
        let remaining = RESEND_SECONDS;

        resendOtpBtn.disabled = true;
        resendTimerEl.textContent = `(${remaining}s)`;

        clearInterval(resendInterval);

        resendInterval = setInterval(() => {
            remaining -= 1;
            resendTimerEl.textContent = `(${remaining}s)`;

            if (remaining <= 0) {
                clearInterval(resendInterval);
                resendInterval = null;

                resendOtpBtn.disabled = false;
                resendTimerEl.textContent = '';
            }
        }, 1000);
    }

    function getOtpValue() {
        return Array.from(otpInputs)
            .map((input) => input.value.trim())
            .join('');
    }

    function clearOtp() {
        otpInputs.forEach((input) => {
            input.value = '';
        });
    }

    otpInputs.forEach((input, idx) => {
        input.addEventListener('input', () => {
            input.value = input.value.replace(/\D/g, '').slice(0, 1);

            if (input.value && idx < otpInputs.length - 1) {
                otpInputs[idx + 1].focus();
            }
        });

        input.addEventListener('keydown', (event) => {
            if (
                event.key === 'Backspace' &&
                !input.value &&
                idx > 0
            ) {
                otpInputs[idx - 1].focus();
            }

            if (event.key === 'ArrowLeft' && idx > 0) {
                otpInputs[idx - 1].focus();
            }

            if (
                event.key === 'ArrowRight' &&
                idx < otpInputs.length - 1
            ) {
                otpInputs[idx + 1].focus();
            }
        });

        input.addEventListener('keyup', (event) => {
            if (event.key === 'Enter') {
                verifyOtp();
            }
        });
    });

    otpContainer.addEventListener('paste', (event) => {
        const pasted = (event.clipboardData || window.clipboardData)
            .getData('text')
            .replace(/\D/g, '')
            .slice(0, 4);

        if (!pasted) return;

        event.preventDefault();

        otpInputs.forEach((input, idx) => {
            input.value = pasted[idx] || '';
        });

        if (pasted.length === 4) {
            otpInputs[3].focus();
        }
    });

    async function sendOtp() {
        const mobile = mobileInput.value.trim();

        if (!/^\d{10}$/.test(mobile)) {
            showMessage(
                'Please enter a valid 10-digit mobile number.',
                'error'
            );

            mobileInput.focus();
            return;
        }

        sendOtpBtn.disabled = true;
        sendOtpBtn.classList.add('loading');

        try {
            const response = await fetch(
                `send_otp.php?mobile=${encodeURIComponent(mobile)}`,
                {
                    method: 'GET',
                    credentials: 'same-origin',
                    headers: {
                        'Accept': 'application/json',
                    },
                }
            );

            const result = await response.json().catch(() => ({}));

            showMessage(
                result.message || 'Unable to send OTP.',
                result.status === 'success' ? 'success' : 'error'
            );

            if (response.ok && result.status === 'success') {
                mobileSection.hidden = true;
                otpSection.hidden = false;

                maskedMobile.textContent = maskMobile(mobile);

                clearOtp();
                otpInputs[0].focus();

                startResendTimer();
            }
        } catch (error) {
            console.error('Send OTP error:', error);

            showMessage(
                'An error occurred. Please try again.',
                'error'
            );
        } finally {
            sendOtpBtn.disabled = false;
            sendOtpBtn.classList.remove('loading');
        }
    }

    async function verifyOtp() {
        const mobile = mobileInput.value.trim();
        const otp = getOtpValue();

        if (!/^\d{4}$/.test(otp)) {
            showMessage(
                'Please enter the 4-digit OTP.',
                'error'
            );

            otpInputs[0].focus();
            return;
        }

        verifyOtpBtn.disabled = true;
        verifyOtpBtn.classList.add('loading');

        const formData = new FormData();
        formData.append('mobile', mobile);
        formData.append('otp', otp);

        try {
            const csrfToken = getCookie('csrftoken');

            if (!csrfToken) {
                showMessage(
                    'Your session has expired. Please refresh the page and try again.',
                    'error'
                );

                return;
            }

            const response = await fetch('verify_otp.php', {
                method: 'POST',
                body: formData,
                credentials: 'same-origin',
                headers: {
                    'X-CSRFToken': csrfToken,
                    'Accept': 'application/json',
                },
            });

            const result = await response.json().catch(() => ({}));

            if (response.ok && result.status === 'success') {
                showMessage(
                    'Login successful! Redirecting...',
                    'success'
                );

                setTimeout(() => {
                    window.location.href = 'dashboard.php';
                }, 500);
            } else {
                showMessage(
                    result.message || 'Invalid OTP. Please try again.',
                    'error'
                );

                clearOtp();
                otpInputs[0].focus();
            }
        } catch (error) {
            console.error('Verify OTP error:', error);

            showMessage(
                'An error occurred. Please try again.',
                'error'
            );
        } finally {
            verifyOtpBtn.disabled = false;
            verifyOtpBtn.classList.remove('loading');
        }
    }

    sendOtpBtn.addEventListener('click', sendOtp);

    verifyOtpBtn.addEventListener('click', verifyOtp);

    resendOtpBtn.addEventListener('click', () => {
        if (!resendOtpBtn.disabled) {
            sendOtp();
        }
    });

    changeNumberBtn.addEventListener('click', () => {
        clearInterval(resendInterval);
        resendInterval = null;

        otpSection.hidden = true;
        mobileSection.hidden = false;

        resendOtpBtn.disabled = false;
        resendTimerEl.textContent = '';

        mobileInput.focus();
        showMessage('');
    });
});
