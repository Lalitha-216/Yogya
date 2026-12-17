import { useEffect, useRef, useState } from "react";
import { supabase } from "../lib/supabase";
import "./auth.css";

const OTP_COOLDOWN_SECONDS = 30;
const INDIA_COUNTRY_CODE = "+91";

function normalizeIndianPhone(phone) {
  const value = phone.trim();

  if (/^[6-9]\d{9}$/.test(value)) {
    return value;
  }

  if (/^91[6-9]\d{9}$/.test(value)) {
    return value.slice(2);
  }

  if (/^\+91[6-9]\d{9}$/.test(value)) {
    return value.slice(3);
  }

  return null;
}

export default function PhoneAuth({ onAuthenticated }) {
  const [phone, setPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [step, setStep] = useState("phone");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [cooldown, setCooldown] = useState(0);
  const mountedRef = useRef(true);
  const submissionRef = useRef(false);
  const cooldownUntilRef = useRef(0);
  const phoneInputRef = useRef(null);
  const otpInputRef = useRef(null);

  useEffect(() => {
    mountedRef.current = true;

    const timer = window.setInterval(() => {
      if (!mountedRef.current) return;

      const remaining = Math.max(
        0,
        Math.ceil((cooldownUntilRef.current - Date.now()) / 1000),
      );
      setCooldown(remaining);
    }, 1000);

    return () => {
      mountedRef.current = false;
      window.clearInterval(timer);
    };
  }, []);

  useEffect(() => {
    if (step === "otp") {
      otpInputRef.current?.focus();
    } else {
      phoneInputRef.current?.focus();
    }
  }, [step]);

  const normalizedPhone = normalizeIndianPhone(phone);
  const e164Phone = normalizedPhone ? `${INDIA_COUNTRY_CODE}${normalizedPhone}` : "";

  async function requestOtp(event) {
    event?.preventDefault();

    if (submissionRef.current) return;

    setError("");
    setSuccess("");

    if (!normalizedPhone) {
      setError("Enter a valid 10-digit Indian phone number.");
      return;
    }

    submissionRef.current = true;
    setLoading(true);

    try {
      const { error: otpError } = await supabase.auth.signInWithOtp({
        phone: e164Phone,
      });

      if (!mountedRef.current) return;

      if (otpError) {
        setError("Could not send the OTP. Check the number and try again.");
        return;
      }

      setStep("otp");
      setOtp("");
      cooldownUntilRef.current = Date.now() + OTP_COOLDOWN_SECONDS * 1000;
      setCooldown(OTP_COOLDOWN_SECONDS);
      setSuccess("OTP sent. Enter the 6-digit code.");
    } catch {
      if (mountedRef.current) {
        setError("Unable to reach the authentication service. Check your connection and try again.");
      }
    } finally {
      submissionRef.current = false;
      if (mountedRef.current) {
        setLoading(false);
      }
    }
  }

  async function verifyOtp(event) {
    event?.preventDefault();

    if (submissionRef.current) return;

    setError("");
    setSuccess("");

    if (!/^\d{6}$/.test(otp)) {
      setError("Enter the 6-digit OTP.");
      return;
    }

    if (!normalizedPhone) {
      setError("Enter a valid 10-digit Indian phone number.");
      setStep("phone");
      return;
    }

    submissionRef.current = true;
    setLoading(true);

    try {
      const { error: verifyError } = await supabase.auth.verifyOtp({
        phone: e164Phone,
        token: otp,
        type: "sms",
      });

      if (!mountedRef.current) return;

      if (verifyError) {
        setError("The OTP could not be verified. Check the code and try again.");
        return;
      }

      const { data, error: sessionError } = await supabase.auth.getSession();

      if (!mountedRef.current) return;

      if (sessionError) {
        setError("Verification succeeded, but the authenticated session could not be retrieved.");
        return;
      }

      if (!data?.session) {
        setError("Verification succeeded, but no authenticated session was found.");
        return;
      }

      setSuccess("Phone verified successfully.");
      onAuthenticated?.(data?.session);
    } catch {
      if (mountedRef.current) {
        setError("Unable to complete verification. Check your connection and try again.");
      }
    } finally {
      submissionRef.current = false;
      if (mountedRef.current) {
        setLoading(false);
      }
    }
  }

  async function resendOtp() {
    if (submissionRef.current || Date.now() < cooldownUntilRef.current) {
      if (Date.now() < cooldownUntilRef.current) {
        const remaining = Math.max(
          1,
          Math.ceil((cooldownUntilRef.current - Date.now()) / 1000),
        );
        setCooldown(remaining);
      }
      return;
    }

    await requestOtp();
  }

  function changePhone(event) {
    setPhone(event.target.value.slice(0, 13));
    setError("");
  }

  function changeOtp(event) {
    setOtp(event.target.value.replace(/\D/g, "").slice(0, 6));
    setError("");
  }

  function returnToPhone() {
    setStep("phone");
    setOtp("");
    setError("");
    setSuccess("");
    setCooldown(0);
    cooldownUntilRef.current = 0;
  }

  return (
    <section className="phone-auth" aria-labelledby="phone-auth-title">
      <div className="phone-auth-card">
        <div className="phone-auth-heading">
          <div className="phone-auth-mark" aria-hidden="true">Y</div>
          <div>
            <p className="phone-auth-kicker">YOGYA / యోగ్య</p>
            <h2 id="phone-auth-title">
              {step === "phone"
                ? "Phone verification"
                : "Enter verification code"}
            </h2>
          </div>
        </div>

        {step === "phone" ? (
          <form onSubmit={requestOtp} aria-busy={loading}>
            <label className="phone-auth-label" htmlFor="phone-number">
              Phone number <span>/ ఫోన్ నంబర్</span>
            </label>
            <div className="phone-auth-phone-row">
              <span className="phone-auth-country" role="img" aria-label="India country code">
                <span aria-hidden="true">🇮🇳</span> +91
              </span>
              <input
                ref={phoneInputRef}
                id="phone-number"
                name="phone"
                type="tel"
                inputMode="numeric"
                autoComplete="tel-national"
                placeholder="10-digit phone number"
                value={phone}
                onChange={changePhone}
                disabled={loading}
                required
                pattern="(?:\+?91)?[6-9][0-9]{9}"
                maxLength={13}
                aria-invalid={Boolean(error)}
                aria-describedby={error ? "phone-auth-phone-message phone-auth-phone-help" : "phone-auth-phone-help"}
              />
            </div>

            <p className="phone-auth-help" id="phone-auth-phone-help">
              We will send a 6-digit SMS code. / మేము 6-అంకెల SMS కోడ్ పంపుతాము.
            </p>

            {error && (
              <div className="phone-auth-message phone-auth-error" id="phone-auth-phone-message" role="alert">
                {error}
              </div>
            )}
            <p className="phone-auth-loading" role="status" aria-live="polite">
              {loading ? "Sending OTP." : ""}
            </p>

            <button className="phone-auth-primary" type="submit" disabled={loading}>
              {loading ? "Sending..." : "Send OTP"}
            </button>
          </form>
        ) : (
          <form onSubmit={verifyOtp} aria-busy={loading}>
            <p className="phone-auth-confirmation">
              Code sent to <strong>{e164Phone}</strong>
            </p>

            <label className="phone-auth-label" htmlFor="phone-otp">
              6-digit OTP <span>/ ఆరు అంకెల OTP</span>
            </label>
            <input
              ref={otpInputRef}
              id="phone-otp"
              name="otp"
              className="phone-auth-otp"
              type="text"
              inputMode="numeric"
              autoComplete="one-time-code"
              placeholder="000000"
              value={otp}
              onChange={changeOtp}
              disabled={loading}
              required
              pattern="[0-9]{6}"
              maxLength={6}
              aria-invalid={Boolean(error)}
              aria-describedby={error ? "phone-auth-otp-message" : success ? "phone-auth-otp-success" : undefined}
            />

            {error && (
              <div className="phone-auth-message phone-auth-error" id="phone-auth-otp-message" role="alert">
                {error}
              </div>
            )}
            {!error && success && (
              <div className="phone-auth-message phone-auth-success" id="phone-auth-otp-success" role="status">
                {success}
              </div>
            )}
            <p className="phone-auth-loading" role="status" aria-live="polite">
              {loading ? "Verifying OTP." : ""}
            </p>

            <button className="phone-auth-primary" type="submit" disabled={loading}>
              {loading ? "Verifying..." : "Verify OTP"}
            </button>

            <div className="phone-auth-actions">
              <button
                type="button"
                className="phone-auth-text-button"
                onClick={resendOtp}
                disabled={loading || cooldown > 0}
              >
                {cooldown > 0 ? `Resend in ${cooldown}s` : "Resend OTP"}
              </button>
              <button
                type="button"
                className="phone-auth-text-button"
                onClick={returnToPhone}
                disabled={loading}
              >
                Change phone number
              </button>
            </div>
          </form>
        )}
      </div>
    </section>
  );
}
