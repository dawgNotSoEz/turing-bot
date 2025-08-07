# 🤖 Discord Bot OAuth2 Permissions Guide

## 🔑 **Required Permissions for Your SGT Programming Community Bot**

Based on your bot's commands and functionality, here are the exact permissions needed:

### ✅ **ESSENTIAL PERMISSIONS** (Must Have)

#### **Text Permissions**
- ✅ **Send Messages** - All commands send responses  
- ✅ **Send Messages in Threads** - Thread support
- ✅ **Embed Links** - All commands use rich embeds
- ✅ **Attach Files** - For any file uploads/downloads
- ✅ **Read Message History** - Context for commands
- ✅ **Add Reactions** - Interactive command responses
- ✅ **Use Slash Commands** - Your bot uses slash commands

#### **Role Management** 
- ✅ **Manage Roles** - Required for `/register` and rank assignments
  - Assigns department roles (CSE, ECE, BCA)
  - Assigns rank roles (Newbie → Master progression)
  - Updates roles when users advance

#### **Moderation Permissions**
- ✅ **Manage Messages** - Delete spam/inappropriate content
- ✅ **Read Message History** - Monitor messages for moderation

#### **General Permissions**
- ✅ **View Channels** - Access to channels
- ✅ **Use External Emojis** - Enhanced embed experience

### 🚫 **NOT NEEDED** (Your Bot Doesn't Use These)
- ❌ Ban Members
- ❌ Kick Members  
- ❌ Manage Channels
- ❌ Manage Server
- ❌ Administrator
- ❌ Voice Permissions (any)

---

## 🔗 **EXACT OAUTH2 URL TO USE**

Copy this URL and replace `YOUR_BOT_CLIENT_ID` with your actual bot's Client ID:

```
https://discord.com/api/oauth2/authorize?client_id=YOUR_BOT_CLIENT_ID&permissions=414464724032&scope=bot%20applications.commands
```

### **Permission Integer Breakdown**: `414464724032`

This number represents these specific permissions:
- View Channels
- Send Messages  
- Send Messages in Threads
- Embed Links
- Attach Files
- Read Message History
- Add Reactions
- Use Slash Commands
- Manage Roles
- Manage Messages
- Use External Emojis

---

## 🎯 **Step-by-Step Setup**

### 1. **Get Your Bot's Client ID**
1. Go to [Discord Developer Portal](https://discord.com/developers/applications)
2. Select your application
3. Copy the **Application ID** (this is your Client ID)

### 2. **Create Invite URL**
Replace `YOUR_BOT_CLIENT_ID` in this URL:
```
https://discord.com/api/oauth2/authorize?client_id=YOUR_BOT_CLIENT_ID&permissions=414464724032&scope=bot%20applications.commands
```

### 3. **Alternative: Use Discord Developer Portal**
1. Go to your application → **OAuth2** → **URL Generator**
2. **Scopes**: Check `bot` and `applications.commands`
3. **Bot Permissions**: Check these boxes:
   - ✅ View Channels
   - ✅ Send Messages
   - ✅ Send Messages in Threads  
   - ✅ Manage Messages
   - ✅ Embed Links
   - ✅ Attach Files
   - ✅ Read Message History
   - ✅ Add Reactions
   - ✅ Use Slash Commands
   - ✅ Manage Roles
   - ✅ Use External Emojis

---

## ⚠️ **CRITICAL SETUP REQUIREMENTS**

### **Role Hierarchy**
Your bot's role must be **HIGHER** than the roles it manages:
- Place bot role above all department roles (CSE, ECE, BCA)
- Place bot role above all rank roles (Newbie, Junior, etc.)

### **Required Server Setup**
Your server needs these roles (create them if missing):
- **Department Roles**: CSE, ECE, BCA
- **Rank Roles**: Newbie, Junior, Intermediate, Advanced, Expert, Master, Grandmaster
- **Permission Roles**: Mentor, Lead (for admin commands)

---

## 🔧 **Configuration After Invite**

### 1. **Update settings.py**
Make sure your `config/settings.py` has correct role IDs:

```python
# Department role IDs (get from Discord)
department_roles = {
    "CSE": 123456789012345678,    # Replace with actual role ID
    "ECE": 123456789012345679,    # Replace with actual role ID  
    "BCA": 123456789012345680     # Replace with actual role ID
}

# Rank role IDs (get from Discord)
rank_roles = {
    "newbie": 123456789012345681,
    "junior": 123456789012345682,
    # ... etc
}
```

### 2. **Test Commands**
After inviting, test these critical functions:
- `/register` - Should assign department + newbie role
- `/help` - Should show all commands
- `/status` - Should show user progress
- Moderation should delete spam messages

---

## 💡 **Pro Tips**

1. **Start Minimal**: You can always add more permissions later
2. **Role Position**: Bot role position in server settings matters!  
3. **Channel Permissions**: Override channel permissions if needed
4. **Testing**: Use a test server first before production

---

## 🚨 **What Happens If Permissions Are Missing?**

| Missing Permission | Bot Behavior |
|-------------------|--------------|
| Send Messages | ❌ Commands won't work at all |
| Embed Links | ❌ Commands will send plain text (ugly) |
| Manage Roles | ❌ `/register` fails, no role assignments |
| Manage Messages | ❌ Moderation features disabled |
| Slash Commands | ❌ No slash commands appear |

**Bottom Line**: Use the exact permissions above for full functionality!

---

**Your OAuth2 URL Template**:
```
https://discord.com/api/oauth2/authorize?client_id=YOUR_BOT_CLIENT_ID&permissions=414464724032&scope=bot%20applications.commands
```

Replace `YOUR_BOT_CLIENT_ID` and you're ready to invite your bot! 🚀
