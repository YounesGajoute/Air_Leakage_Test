# Security Notes

## ⚠️ IMPORTANT SECURITY INFORMATION

### Default Passwords

**CRITICAL:** This system comes with default passwords that **MUST be changed** immediately after installation.

#### Default Credentials:
- **Admin User:** `admin` / `1234` (or `9012` depending on configuration)
- **Maintenance User:** `maintenance` / `1234` (or `9012`)
- **Operator User:** `operator` / `1234` (or `9012`)

**⚠️ These are development defaults and MUST be changed in production!**

### Changing Default Passwords

1. **After First Login:**
   - Log in with default credentials
   - Navigate to Settings → User Management
   - Change password for all users immediately

2. **Environment Variable Method (Recommended):**
   - Copy `backend/.env.example` to `backend/.env`
   - Set `DEFAULT_PASSWORD` to a secure value
   - Restart the backend server

### Security Best Practices

1. **Change Default Passwords Immediately**
   - Never use default passwords in production
   - Use strong passwords (minimum 8 characters, mix of letters, numbers, symbols)

2. **Environment Variables**
   - Never commit `.env` files to version control
   - Use `.env.example` as a template
   - Keep secrets out of source code

3. **Database Security**
   - Database files contain sensitive user data
   - Keep database files in secure locations
   - Implement regular backups
   - Never commit database files to version control

4. **Network Security**
   - Use HTTPS in production
   - Configure firewall rules appropriately
   - Limit network access to necessary ports only

5. **Session Security**
   - Sessions expire after configured timeout
   - Use secure cookies in production (HTTPS required)
   - Implement proper logout functionality

6. **API Security**
   - All API endpoints require authentication (except login)
   - Role-based access control is enforced
   - Input validation is performed on all endpoints

### Reporting Security Issues

If you discover a security vulnerability, please:
1. Do NOT create a public issue
2. Contact the project maintainers privately
3. Provide detailed information about the vulnerability

### Security Checklist for Deployment

- [ ] Changed all default passwords
- [ ] Set secure `SECRET_KEY` in environment variables
- [ ] Configured HTTPS (production)
- [ ] Enabled secure cookies (production)
- [ ] Configured firewall rules
- [ ] Set up database backups
- [ ] Reviewed and restricted user permissions
- [ ] Disabled debug mode in production
- [ ] Configured proper logging
- [ ] Set up monitoring and alerting

---

**Last Updated:** 2025-01-27

