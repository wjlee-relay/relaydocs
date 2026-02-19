# RelayDocs — Setup Guide
## Your Protection Engineering Document Portal

---

## What You Have

```
relaydocs/
├── app.py                  ← The backend (brain of the site)
├── requirements.txt        ← Python packages needed
├── relaydocs.db            ← Database (created automatically on first run)
├── static/
│   ├── index.html          ← The public-facing portal your customers use
│   └── uploads/            ← Where uploaded PDFs are stored
└── templates/
    ├── login.html          ← Admin login page
    └── admin.html          ← Admin dashboard (upload, manage, team)
```

---

## Step 1 — Install Python

1. Go to https://www.python.org/downloads/
2. Download Python 3.11 or newer
3. **IMPORTANT**: During install, check ✅ "Add Python to PATH"
4. Click Install

To verify it worked, open Terminal (Mac) or Command Prompt (Windows) and type:
```
python --version
```
You should see something like `Python 3.11.x`

---

## Step 2 — Set Up the Project

Open Terminal / Command Prompt and run these commands one at a time:

```bash
# Go into your project folder (adjust path to where you saved it)
cd path/to/relaydocs

# Install the required packages
pip install -r requirements.txt
```

---

## Step 3 — Run the Website

```bash
python app.py
```

You'll see:
```
✅ Default admin created — username: admin, password: changeme123
🚀 RelayDocs running at http://localhost:5000
📁 Admin panel at http://localhost:5000/admin
```

Now open your browser and go to:
- **http://localhost:5000** → The portal your customers will use
- **http://localhost:5000/admin** → Your admin dashboard

---

## Step 4 — First Login & Setup

1. Go to http://localhost:5000/admin
2. Log in with:
   - Username: `admin`
   - Password: `changeme123`
3. **Immediately** add a new team member with a strong password
4. Then delete or avoid using the default admin account

---

## Step 5 — Upload Your First Document

1. In the admin panel, click **Upload Doc**
2. Fill in:
   - **Title**: e.g. "SIPROTEC 5 — Initial Commissioning WI"
   - **Device**: SIPROTEC 5
   - **Type**: Work Instruction
   - **Version**: V1.0 (optional)
   - **Notes**: Brief description (optional)
3. Drag & drop your PDF or click to browse
4. Click **Upload Document**

That's it! Go to http://localhost:5000 and it'll appear in the portal immediately.

---

## Step 6 — Add Team Members

1. Go to Admin → **Team Members**
2. Enter a username and password for each colleague
3. They can log into /admin and upload/manage documents too

---

## Important Security Notes

Before sharing this with customers or putting it on the internet:

1. **Change the secret key** in `app.py` line 12:
   ```python
   app.secret_key = 'CHANGE-THIS-TO-A-RANDOM-SECRET-KEY'
   ```
   Replace with a long random string like: `'x7k#mP9@qL2vN5jR8wT1'`

2. **Change the default password** immediately after first login

3. The portal is **public** — anyone with the URL can browse and download documents.
   This is fine if documents are for customers, but let me know if you need a password
   for customers too and we can add that.

---

## Running It Every Day

Each time you want to use the site, open Terminal and run:
```bash
cd path/to/relaydocs
python app.py
```

The site will be available at http://localhost:5000

**Note**: This only works on your computer right now. To make it accessible
on the internet (so customers can reach it), we need to deploy it to a server.
That's the next step — let Claude know when you're ready!

---

## Deploying Online (Next Step)

When you're ready to put this on the internet, the easiest free option is **Render.com**:
1. Create a free account at render.com
2. Connect your project
3. Your site gets a public URL like `https://relaydocs.onrender.com`

Ask Claude to walk you through this step when you're ready.

---

## Troubleshooting

**"python is not recognized"** → Python wasn't added to PATH. Reinstall and check the box.

**"No module named flask"** → Run `pip install -r requirements.txt` again

**Site shows blank page** → Make sure you ran `python app.py` and it says "running"

**Port already in use** → Change `port=5000` to `port=5001` in the last line of app.py

---

*Built for your protection engineering team. Questions? Ask Claude!*
