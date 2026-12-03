# Crave IT – Food Partner

A Flask starter web app for a Smart Personalized Food Recommendation and Delivery System.

## Included modules
- Food profile and preferences (diet type, cuisine, allergies, calorie goal)
- Food search and menu
- Transparent rule-based personalized recommendations
- Cart and demo checkout
- Order status page
- Feedback and ratings
- SQLite database

## Run locally
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Run:
   ```bash
   python -m venv .venv
   # Windows:
   .venv\\Scripts\\activate
   # macOS/Linux:
   source .venv/bin/activate
   pip install -r requirements.txt
   python app.py
   ```
4. Open http://127.0.0.1:5000

## Push to GitHub
Create an empty GitHub repository, then run:
```bash
git init
git add .
git commit -m "Initial Crave IT project"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/crave-it-food-partner.git
git push -u origin main
```

## Deploy on Render
1. Sign in to Render and choose **New + → Web Service**.
2. Connect your GitHub account and select this repository.
3. Render detects `render.yaml`; otherwise use:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:app`
4. Deploy and open the generated `onrender.com` URL.

## Important demo limitations
- Checkout is simulated. It does not collect money or connect to a payment gateway.
- Order tracking shows the saved order status; it is not live GPS tracking.
- Recommendations are a transparent rule-based baseline, not a trained TensorFlow/deep-learning model.
- SQLite is suitable for a demo. For a production deployment, use managed PostgreSQL and persistent storage.
- Do not enter real medical information. Allergy and diet fields are used only for basic menu filtering.
