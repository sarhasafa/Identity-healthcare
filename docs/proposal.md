# Project Synopsis & Proposal: Ayurvedic Healthcare Identity Framework

**PROJECT TITLE**: Ayurvedic: An Advanced Healthcare Identity Security Framework with Social OAuth 2.0 & Multi-Factor Authentication

**CANDIDATE DETAILS**:
- **Name**: [Candidate Name]
- **Register No**: 25235
- **Course**: Bachelor of Computer Applications (BCA)
- **Institute**: Yenepoya Institute of Arts, Science, Commerce and Management
- **Place**: Balmatta, Mangalore
- **Date**: April 2026

**GUIDE DETAILS**:
- **Internal Guide**: [Internal Guide Name]
- **Designation**: Assistant Professor, Dept. of Computer Science
- **Institute**: YIASCM, Mangalore

---

## 1. Executive Summary
The healthcare industry is currently facing an unprecedented wave of cyber threats targeting sensitive patient data. Traditional authentication methods are no longer sufficient to protect the integrity of clinical records. **Ayurvedic** is an advanced identity security framework designed to harden the authentication perimeter of healthcare portals. By integrating institutional Google OAuth 2.0 and mandatory TOTP-based Multi-Factor Authentication, Ayurvedic establishes a "Zero-Trust" environment for clinical data access.

## 2. Rational for Project Selection
The choice of an advanced identity framework for healthcare stems from the critical need for data privacy in the modern digital medical landscape. This project bridges the gap between complex cryptographic security and clinical usability. By implementing industry-standard protocols such as OAuth 2.0 and TOTP, the project demonstrates how "Identity Hardening" can be integrated into specialized medical portals. It addresses real-world requirements for role-based access control (RBAC) and clinical accountability.

## 3. Problem Statement
The vulnerability of Healthcare Information Systems (HIS) often lies at the authentication layer. Conventional password-only authentication is increasingly vulnerable to phishing, credential stuffing, and social engineering. Compromised clinical accounts lead to the exposure of sensitive Patient Health Information (PHI), resulting in severe legal and ethical consequences. The core challenge is to architect a robust, multi-layered identity framework that enforces strict security (Zero-Trust) without hindering the rapid clinical workflows required in emergency medical environments.

## 4. Project Objectives
- **Identity Hardening**: Transitioning from single-factor to multi-factor authentication for all medical staff.
- **Institutional Social Sign-On**: Implementing secure Google OAuth 2.0 mapping to ensure only authorized domain emails can access the portal.
- **Clinical Re-Authentication**: Forcing a fresh MFA check for high-stakes actions like prescribing controlled medications.
- **Real-Time Telemetry Security**: Ensuring clinical vitals are delivered via secure, session-validated WebSockets.
- **Privacy Compliance**: Aligning the system architecture with modern clinical privacy standards (e.g., AES-256 encryption at rest).

## 5. Proposed Technology Stack
| Layer | Technology | Rationale |
|-------|------------|-----------|
| **Frontend** | HTML5, CSS3 (Deep-Sea Aesthetic), JavaScript | Professional, low-latency interface for clinical environments. |
| **Backend** | Python 3.11, Flask | Lightweight, secure, and extensible web framework. |
| **Database** | SQLite3, SQLAlchemy ORM | Relational data management with transparent encryption properties. |
| **Authentication** | Authlib (OAuth 2.0) | Industry-standard social identity integration. |
| **Security Factors**| PyOTP, QRcode | Reliable implementation of Time-based One-Time Passwords. |
| **Data Protection** | Cryptography (AES-256) | Robust encryption for patient names and diagnoses at rest. |
| **Communication** | Flask-SocketIO | Real-time, low-latency delivery of clinical vitals. |

## 6. Methodology & Process Description
The project utilizes an **Iterative and Incremental Development Methodology**, built in distinct security phases:

1.  **Core Architecture**: Database modeling with transparent encryption layers.
2.  **Unified Auth Gateway**: Intercepts all requests, offering both traditional and social login options.
3.  **Identity Resolver**: Maps incoming Google identities to pre-authorized institutional roles (Doctor/Nurse/Admin).
4.  **MFA Sentinel**: Enforces a "Pending Verification" state, blocking access to clinical routes until the secondary TOTP challenge is passed.
5.  **Clinical Command Centers**: Dedicated environments for medical staff with additional "Re-Auth" security for high-risk actions.

## 7. Scope of Work & Timeline (45 Days)
| Phase | Duration | Focus |
|-------|----------|-------|
| **Phase 1** | Day 1-10 | Proposal & Privacy Architecture (HLD) and database encryption hooks. |
| **Phase 2** | Day 11-20 | Google OAuth setup and Identity Resolver logic. |
| **Phase 3** | Day 21-35 | MFA integration, Clinical Dashboard development, and Re-Auth pipeline. |
| **Phase 4** | Day 36-45 | Rigorous testing, LLD finalization, and Final Report. |

## 8. Testing Strategies
- **End-to-End Testing**: Simulating complete clinical journeys from login to patient discharge.
- **Security Stress Testing**: Validating session isolation and MFA bypass prevention.
- **Integration Testing**: Ensuring real-time vitals pulse correctly synchronizes across authorized medical dashboards.

## 9. Risk Assessment & Mitigation
| Risk | Impact | Mitigation Strategy |
|------|--------|---------------------|
| **Credential Phishing** | Critical | **MFA Sentinel** ensures that even with a stolen password, the attacker cannot access clinical data. |
| **OAuth Downtime** | Medium | Implement **Local Fallback Auth** with scrypt-hashed credentials. |
| **Session Hijacking** | High | Use **Secure Cookies** and **Talisman CSP** to prevent XSS. |
| **Data Leak at Rest** | Critical | **AES-256 Encryption** on patient columns ensures data safety. |

## 10. Conclusion
Ayurvedic stands as a significant advancement in clinical identity management. By treating "Identity as a Vital," the system ensures that patient privacy is protected by modern, scalable, and resilient security protocols. It demonstrates that advanced security can be both invisible and invincible in high-stakes medical environments.
