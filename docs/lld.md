# Low-Level Design (LLD): Ayurvedic Healthcare Identity

## 1. Introduction
### 1.1 Scope of the Document
This document provides the Low-Level Design (LLD) for the **Ayurvedic Healthcare Identity** system. It details the granular implementation logic, database schemas, and sequence flows for authentication and clinical data protection.

### 1.2 Intended Audience
- Implementation Engineers
- QA / Testing Teams
- System Maintainers

---

## 2. Authentication Logic & Sequence
### 2.1 Multi-Factor Authentication Sequence
The following sequence flow illustrates the transition from primary login to the finalized MFA session.

```mermaid
sequenceDiagram
    participant U as Medical Professional
    participant A as Flask Application
    participant G as Google OAuth
    participant P as PyOTP Engine
    participant D as SQLite DB

    U->>A: Clicks "Sign in with Google"
    A->>G: Redirect to Google Identity
    G-->>U: Prompt for Credentials
    U->>G: Enter Institutional Credentials
    G-->>A: Callback with ID Token (Sub, Email)
    A->>D: Resolve Identity & Role
    D-->>A: User record (MFA Required: True)
    A->>A: Set session['pending_2fa_user_id']
    A-->>U: Redirect to /verify-2fa
    U->>A: Submit 6-digit TOTP
    A->>P: verify(otp_code, totp_secret)
    P-->>A: True
    A->>A: Set session['mfa_verified_at']
    A-->>U: Grant Dashboard Access
```

---

## 3. Data Schema & Models
### 3.1 Table: User
Stores identity details and security factors.
| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `id` | INTEGER | PK | Internal identifier. |
| `full_name`| VARCHAR(150)| NOT NULL | Professional name. |
| `email` | VARCHAR(150)| UNIQUE, NOT NULL| Institutional email address. |
| `role` | VARCHAR(50) | NOT NULL | Doctor, Nurse, Admin. |
| `google_id`| VARCHAR(150)| UNIQUE | Google OpenID identifier. |
| `totp_secret`| VARCHAR(32)| NULL | Base32 secret for MFA. |
| `pass_prefix`| VARCHAR(2) | NULL | Recovery fragment 1. |
| `pass_suffix`| VARCHAR(2) | NULL | Recovery fragment 2. |

### 3.2 Table: Patient
Stores clinical data with field-level encryption.
| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER | PK |
| `_name` | VARCHAR(512)| AES-256 Encrypted Name. |
| `_diagnosis`| VARCHAR(512)| AES-256 Encrypted Medical History. |
| `_vital_signs`| VARCHAR(512)| AES-256 Encrypted Vitals. |
| `status` | VARCHAR(50) | Triage status (Stable, Critical). |
| `assigned_doctor_id`| FK(User.id)| Responsible Physician. |

---

## 4. Security Implementation Details
### 4.1 Transparent Encryption (SQLAlchemy)
The `Patient` model uses Python `@property` decorators to manage encryption on-the-fly.
```python
@property
def diagnosis(self):
    return shield.decrypt_data(self._diagnosis)

@diagnosis.setter
def diagnosis(self, value):
    self._diagnosis = shield.encrypt_data(value)
```
This ensures that the database layer only ever sees ciphertext, while the application layer works with plaintext.

### 4.2 Clinical Re-Authentication
Routes marked with `@mfa_reauth_required` force a fresh check if the last MFA verification was more than 5 minutes ago.
```python
def mfa_reauth_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        last_auth = session.get('mfa_verified_at')
        if not last_auth or (datetime.now() - datetime.fromisoformat(last_auth) > timedelta(minutes=5)):
            return redirect(url_for('verify_2fa', reauth=True))
        return f(*args, **kwargs)
    return decorated_function
```

---

## 5. Error Handling & Edge Cases
- **OAuth Callback Failure**: Redirects to `/login` with a "Signal Interrupted" error message.
- **Invalid MFA Code**: Increments a local failure count (transient) and logs the event to `AuditLog`.
- **Session Timeout**: Automatically clears `mfa_verified_at` on cookie expiration.

## 6. Conclusion
The LLD for Ayurvedic provides a technical roadmap for maintaining and extending the identity framework. By utilizing proven cryptographic libraries and structured sequence flows, the system ensures that implementation remains consistent with the high-level security objectives.
