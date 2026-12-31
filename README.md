# Sahakar Connect — SIH26089

A beginner-friendly Flask + MySQL prototype for the **Cooperative Gig Services Platform for Household & Community Services**.

## Included features
- Customer and worker registration/login
- Worker skill profile and cooperative verification
- Service catalogue and booking/scheduling
- Basic matching by service skill + city + worker availability
- Booking status updates
- Customer ratings and feedback
- Admin dashboard and worker verification
- Demo payment status field (no real money is collected)

## Requirements
- Python 3.10+
- MySQL Server and MySQL Workbench
- VS Code (recommended)

## Setup on Windows

1. Extract this ZIP.
2. Open the extracted `SIH26089_Cooperative_Gig_Services_Platform` folder in VS Code.
3. Open VS Code Terminal: **Terminal → New Terminal**.
4. Create a virtual environment:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
5. Install packages:
   ```powershell
   python -m pip install -r requirements.txt
   ```
6. In MySQL Workbench, open `schema.sql` and click the lightning icon to execute it. This creates the database and sample services.
7. Copy `.env.example` to a new file named `.env`. Put your actual MySQL password in `DB_PASSWORD`. Do not upload `.env` to GitHub.
8. Start the website:
   ```powershell
   python app.py
   ```
9. Open `http://127.0.0.1:5000` in your browser.

## Create the admin account
1. Register through the website as a normal customer.
2. In MySQL Workbench run:
   ```sql
   USE sih26089_coop;
   UPDATE users SET role='admin' WHERE email='your-email@example.com';
   ```
3. Log out and log in again. The admin dashboard will appear.

## Demo workflow
1. Register one account with role **Worker**. Choose a skill exactly as shown in the service list (for example, `Plumber`) and enter a city.
2. Verify that worker using the admin account: Dashboard → Manage worker verification.
3. Register/login as a **Customer**, choose the same service and city, then create a booking.
4. Log in as the worker to update booking status.
5. Once completed, the customer can submit a rating.

## Important prototype limitations
- Payment is only represented by a demo status; no payment gateway is connected.
- Location matching uses city + skill, not live GPS.
- Demand insights are not predictive AI yet; real forecasting needs collected booking data and a trained/validated model.
- Verification is an admin approval workflow; real identity-document/KYC checks need a secure, approved provider and privacy review.
- Use test data only. Do not collect real identity documents or payment details in this prototype.
