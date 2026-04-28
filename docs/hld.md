# High-Level Design (HLD): Ayurvedic Healthcare Identity

## 1. Introduction
### 1.1 Scope of the Document
This document provides the High-Level Design (HLD) for the **Ayurvedic Healthcare Identity** system. It outlines the architectural blueprint, security protocols, and data flows necessary to establish a "Zero-Trust" clinical environment. The document focuses on the integration of Social Identity (OAuth 2.0), Multi-Factor Authentication (TOTP), and Role-Based Access Control (RBAC).

### 1.2 Intended Audience
- Project Stakeholders & Mentors
- Security Architects & Auditors
- Full-Stack Implementation Engineers

### 1.3 System Overview
Ayurvedic is a secure, centralized medical portal designed to protect sensitive Patient Health Information (PHI) while ensuring rapid access for verified medical professionals. The system implements "Identity Hardening" by requiring a second security factor for all clinical staff. It utilizes institutional Google Workspace integration for primary authentication and locally managed PyOTP-based TOTP for secondary verification.

---

## 2. Architectural Design
### 2.1 System Architecture
Ayurvedic follows a multi-tiered architecture with a focus on session isolation and security middleware.

```mermaid
graph TD
    User((Medical Staff)) -->|HTTPS| Gateway[Auth Gateway / Proxy]
    Gateway -->|Local/OAuth| AuthEngine[Identity Engine]
    AuthEngine -->|Redirect| Google[Google Identity Services]
    AuthEngine -->|Success| MFASentinel{MFA Sentinel}
    MFASentinel -->|Blocked| MFAPrompt[MFA Challenge Page]
    MFASentinel -->|Verified| Dashboards[Clinical Dashboards]
    
    subgraph "Secure Application Core"
        Dashboards -->|Authorized| DoctorHub[Doctor Hub]
        Dashboards -->|Authorized| NurseHub[Nurse Hub]
        Dashboards -->|Authorized| AdminHub[Admin Hub]
    end
    
    DoctorHub -->|Encrypted Read/Write| DB[(SQLite / AES-256)]
    NurseHub -->|Real-time Vitals| Telemetry[Socket.io Server]
    AdminHub -->|Audit Review| Logs[Audit Log Database]
```

### 2.2 Security Middleware (The Sentinel Pattern)
The application employs a "Sentinel" pattern where a decorator intercepts every request to protected routes.
- **MFA Sentinel**: Checks if `is_2fa_enabled` is True and if the current session has a valid `mfa_verified_at` timestamp.
- **Role Guard**: Enforces RBAC by checking the `user.role` attribute against required permissions for specific endpoints (e.g., `/doctor` vs `/admin`).

---

## 3. Component Design
### 3.1 Identity Resolver (Authlib Integration)
Responsible for the OAuth 2.0 handshake with Google. It extracts the OpenID `sub` and `email`, mapping them to internal `User` records. If a user is new but has an institutional email (e.g., `@yenepoya.edu.in`), it automatically creates a record with the appropriate "Sticky Identity" role.

### 3.2 MFA Sentinel (PyOTP Engine)
Manages the generation and verification of TOTP secrets.
- **Provisioning**: Generates a Base32 secret and renders it as a QR code for mobile authenticator synchronization.
- **Verification**: Validates 6-digit tokens with a 30-second window, updating the session's security state upon success.

### 3.3 Clinical Data Shield (AES-256)
A transparent encryption layer within the SQLAlchemy ORM.
- **Encryption**: Automatically encrypts sensitive fields (`name`, `diagnosis`, `vital_signs`) before committing to SQLite.
- **Decryption**: Decrypts data on-the-fly when accessed via Python properties, ensuring PHI is never stored in plaintext.

---

## 4. API & Interface Catalogue
### 4.1 Authentication Endpoints
| Endpoint | Method | Security Level | Description |
|----------|--------|----------------|-------------|
| `/login/google` | GET | External | Initiates OAuth 2.0 flow with Google. |
| `/setup-2fa` | POST | Authenticated | Links a new MFA device to the user account. |
| `/verify-2fa` | POST | Pending MFA | Finalizes the identity verification process. |
| `/reset-password`| POST | Anonymous | Initiates the recovery pipeline (MFA or Fragments). |

### 4.2 Clinical Telemetry (WebSockets)
| Event | Direction | Payload | Description |
|-------|-----------|---------|-------------|
| `request_vitals`| Client -> Server | `{"patient_id": 1}` | Requests live data for a specific patient. |
| `vitals_update` | Server -> Client | `{"bp": "120/80", ...}` | Delivers real-time clinical metrics. |
| `emergency_alert`| Server -> All | `{"patient": "Name"}` | Broadcasts critical status changes to all nurses. |

---

## 5. Data Architecture
### 5.1 Data Model (High-Level)
- **User**: Identity details, role assignment, and TOTP secrets.
- **Patient**: AES-encrypted clinical records and assigned medical staff.
- **AuditLog**: Immutable record of every high-privilege action and PHI access event.
- **Order**: Clinical prescriptions verified via MFA Re-Auth.

---

## 6. Security Considerations
- **Session Expiry**: Clinical sessions expire after 20 minutes of inactivity; MFA re-auth is required after 5 minutes for prescription routes.
- **Rate Limiting**: All auth endpoints are restricted to 5 attempts per minute per IP to prevent brute-force attacks.
- **Content Security Policy (CSP)**: Enforced via Flask-Talisman to prevent XSS and data injection.

## 7. Conclusion
The HLD of Ayurvedic ensures a robust, scalable, and highly secure foundation for healthcare identity management. By isolating the identity layer from the clinical application layer, the system provides a resilient defense against the most common cyber threats in the medical domain.
