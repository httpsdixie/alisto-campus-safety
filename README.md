# Alisto! - Campus Safety Reporting System

A comprehensive web-based safety reporting system for EVSU-OC (Eastern Visayas State University - Ormoc Campus).

## 🚀 Quick Deployment

### Prerequisites
- Python 3.13+
- PostgreSQL database (recommended: Neon)
- Gmail account with App Password
- Cloudinary account (optional, for cloud storage)

### Environment Setup

1. **Copy environment template:**
   ```bash
   cp .env.example .env
   ```

2. **Configure environment variables in `.env`:**
   - `DATABASE_URL`: PostgreSQL connection string
   - `SESSION_SECRET`: Random secret key for sessions
   - `GMAIL_USER`: Gmail address for notifications
   - `GMAIL_APP_PASSWORD`: Gmail app password
   - `ADMIN_STUDENT_IDS`: Comma-separated admin user IDs
   - `CLOUDINARY_*`: Cloudinary credentials (optional)

### Installation

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Run the application:**
   ```bash
   uvicorn app:app --host 0.0.0.0 --port 8000
   ```

### Deployment Platforms

#### Render (Recommended)
- Uses included `render.yaml` configuration
- Set environment variables in Render dashboard
- Automatic deployments from Git repository

#### Other Platforms
- Ensure Python 3.13+ runtime
- Set all environment variables
- Use `uvicorn app:app --host 0.0.0.0 --port $PORT`

## 📋 Default Admin Credentials

**⚠️ CHANGE IMMEDIATELY AFTER FIRST LOGIN**

- **User ID:** `2025-00001`
- **Username:** `superadmin`
- **Password:** `admin123456`
- **Email:** `admin@evsu-oc.edu.ph`

## 📚 Documentation

- **[User Manual](USER_MANUAL.md)** - Complete user guide with screenshots
- **[Product Requirements](PRD.md)** - Detailed system specifications

## 🔧 Features

- ✅ Registered and anonymous reporting
- ✅ Real-time admin dashboard
- ✅ Email notifications
- ✅ Photo evidence upload
- ✅ Export functionality (CSV/PDF)
- ✅ Mobile-responsive design
- ✅ Rate limiting and security

## 🛡️ Security

- Bcrypt password hashing
- JWT token authentication
- Input sanitization
- Rate limiting
- HTTPS enforcement
- Environment-based configuration

## 📞 Support

For technical support or questions, refer to the User Manual or contact the development team.

---

**Version:** 2.0  
**Last Updated:** December 12, 2025