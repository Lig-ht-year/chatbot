import express from "express";
import pool from "../config/db.js";
import authMiddleware from "../middleware/authMiddleware.js";
import axios from "axios";
import crypto from "crypto";
import  sendVerificationEmail  from "../utils/sendVerificationEmail.js";

const router = express.Router();

/* -------------------- 🟢 INITIATE PAYMENT -------------------- */
router.post("/initialize", authMiddleware, async (req, res) => {
  const { amount, email } = req.body;

  if (!amount || !email) {
    return res.status(400).json({ message: "Amount and email are required" });
  }

  try {
    // Get user info
    const userResult = await pool.query("SELECT * FROM users WHERE id = $1", [
      req.user.id,
    ]);
    const user = userResult.rows[0];

    if (!user.is_verified) {
      // Generate OTP
      const otp = Math.floor(100000 + Math.random() * 900000);

      // Save OTP
      await pool.query(
        "UPDATE users SET otp_code = $1, otp_expires_at = NOW() + INTERVAL '10 minutes' WHERE id = $2",
        [otp, req.user.id]
      );

      // Send email
      await sendVerificationEmail(user.email, otp);

      return res.status(403).json({
        message: "Email not verified. OTP sent to your email.",
      });
    }

    const amountInPesewas = amount * 100;
    const reference = `REF_${Date.now()}_${req.user.id}`;

    // Initialize payment
    const response = await axios.post(
      "https://api.paystack.co/transaction/initialize",
      {
        email,
        amount: amountInPesewas,
        reference,
        callback_url: "https://yourfrontend.com/payment/callback",
      },
      {
        headers: {
          Authorization: `Bearer ${process.env.PAYSTACK_SECRET_KEY}`,
          "Content-Type": "application/json",
        },
      }
    );

    // Save to DB
    await pool.query(
      "INSERT INTO payments (user_id, amount, reference, status) VALUES ($1, $2, $3, $4)",
      [req.user.id, amountInPesewas, reference, "pending"]
    );

    res.status(200).json({
      authorization_url: response.data.data.authorization_url,
      reference,
    });
  } catch (err) {
    console.error("Payment init error:", err.message);
    res.status(500).json({ message: "Error initializing payment" });
  }
});

/* -------------------- 🟢 VERIFY PAYMENT -------------------- */
router.get("/verify/:reference", authMiddleware, async (req, res) => {
  const { reference } = req.params;

  try {
    const response = await axios.get(
      `https://api.paystack.co/transaction/verify/${reference}`,
      {
        headers: {
          Authorization: `Bearer ${process.env.PAYSTACK_SECRET_KEY}`,
        },
      }
    );

    const status = response.data.data.status;

    await pool.query("UPDATE payments SET status = $1 WHERE reference = $2", [
      status,
      reference,
    ]);

    const paymentResult = await pool.query(
      "SELECT * FROM payments WHERE reference = $1",
      [reference]
    );

    if (paymentResult.rows.length === 0) {
      return res.status(404).json({ message: "Payment not found" });
    }

    const payment = paymentResult.rows[0];
    const displayPayment = {
      ...payment,
      amount: payment.amount / 100,
    };

    res.status(200).json({
      status,
      payment: displayPayment,
      paystack: response.data.data,
    });
  } catch (err) {
    console.error("Paystack verify error:", err.response?.data || err.message);
    res.status(500).json({ message: "Error verifying payment" });
  }
});

/* -------------------- 🟢 USER PAYMENT HISTORY -------------------- */
router.get("/my", authMiddleware, async (req, res) => {
  try {
    const result = await pool.query(
      "SELECT * FROM payments WHERE user_id = $1 ORDER BY created_at DESC",
      [req.user.id]
    );

    const payments = result.rows.map((p) => ({
      ...p,
      amount: p.amount / 100,
    }));

    res.status(200).json({ payments });
  } catch (err) {
    console.error("Error fetching payments:", err.message);
    res.status(500).json({ message: "Error fetching payments" });
  }
});

/* -------------------- 🟢 PAYSTACK WEBHOOK -------------------- */
router.post("/webhook", express.raw({ type: "application/json" }), async (req, res) => {
  try {
    const secret = process.env.PAYSTACK_SECRET_KEY;

    // Verify signature
    const hash = crypto
      .createHmac("sha512", secret)
      .update(req.body)
      .digest("hex");

    if (hash !== req.headers["x-paystack-signature"]) {
      console.warn("❌ Invalid Paystack signature");
      return res.status(401).json({ error: "Invalid signature" });
    }

    const event = JSON.parse(req.body.toString());
    const { event: eventType, data } = event;

    console.log("🔔 Paystack Event:", eventType);

    if (eventType === "charge.success") {
      const reference = data.reference;
      const status = data.status;
      const amount = data.amount / 100;
      const email = data.customer.email;

      await pool.query(
        "UPDATE payments SET status = $1, updated_at = NOW() WHERE reference = $2",
        [status, reference]
      );

      console.log(`✅ Payment confirmed: ${email} paid GHS ${amount}`);
    }

    res.status(200).json({ received: true });
  } catch (err) {
    console.error("Webhook error:", err.message);
    res.status(500).json({ error: "Webhook processing failed" });
  }
});

export default router;