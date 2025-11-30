import express from "express";
import pool from "../config/db.js";
import authMiddleware from "../middleware/authMiddleware.js";
import axios from "axios";
import crypto from "crypto";
import sendVerificationEmail from "../utils/sendVerificationEmail.js";

const router = express.Router();

/* -------------------- 🟢 GET ALL AVAILABLE FORMS -------------------- */
router.get("/", async (req, res) => {
  try {
    const result = await pool.query("SELECT * FROM forms ORDER BY created_at DESC");
    res.status(200).json({ forms: result.rows });
  } catch (err) {
    console.error("Error fetching forms:", err.message);
    res.status(500).json({ message: "Error fetching forms" });
  }
});

/* -------------------- 🟢 BUY FORM / INITIALIZE PAYMENT -------------------- */
router.post(":id/purchase", authMiddleware, async (req, res) => {
  const { form_id, email, payment_method } = req.body;

  if (!form_id || !email) {
    return res.status(400).json({ message: "Form ID and email are required" });
  }

  try {
    // Get user info
    const userResult = await pool.query("SELECT * FROM users WHERE id = $1", [req.user.id]);
    const user = userResult.rows[0];

    if (!user.is_verified) {
      // Generate OTP for email verification
      const otp = Math.floor(100000 + Math.random() * 900000);

      await pool.query(
        "UPDATE users SET otp_code = $1, otp_expires_at = NOW() + INTERVAL '10 minutes' WHERE id = $2",
        [otp, req.user.id]
      );

      await sendVerificationEmail(user.email, otp);

      return res.status(403).json({
        message: "Email not verified. Verification code sent to your email.",
      });
    }

    // Check if form exists
    const formResult = await pool.query("SELECT * FROM forms WHERE id = $1", [form_id]);
    if (formResult.rows.length === 0) {
      return res.status(404).json({ message: "Form not found or unavailable." });
    }

    const form = formResult.rows[0];
    const amount = parseFloat(form.price);
    const amountInPesewas = amount * 100;
    const reference = `FORM_${form_id}_${Date.now()}_${req.user.id}`;

    // Initialize Paystack payment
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

    // Save payment info to DB
    const paymentResult = await pool.query(
      "INSERT INTO payments (user_id, form_id, amount, reference, status, payment_method) VALUES ($1, $2, $3, $4, $5, $6) RETURNING *",
      [req.user.id, form_id, amountInPesewas, reference, "pending", payment_method || "paystack"]
    );

    res.status(200).json({
      message: "Payment initialized successfully",
      authorization_url: response.data.data.authorization_url,
      reference,
      payment: paymentResult.rows[0],
    });
  } catch (err) {
    console.error("Error buying form:", err.message);
    res.status(500).json({ message: "Error initializing payment for form" });
  }
});

/* -------------------- 🟢 VERIFY PAYMENT AND LINK FORM -------------------- */
router.get("/verify/:reference", authMiddleware, async (req, res) => {
  const { reference } = req.params;

  try {
    // Verify payment with Paystack
    const response = await axios.get(
      `https://api.paystack.co/transaction/verify/${reference}`,
      {
        headers: {
          Authorization: `Bearer ${process.env.PAYSTACK_SECRET_KEY}`,
        },
      }
    );

    const { status, amount, customer } = response.data.data;

    // Update payment status
    const updateResult = await pool.query(
      "UPDATE payments SET status = $1, updated_at = NOW() WHERE reference = $2 RETURNING *",
      [status, reference]
    );

    if (updateResult.rows.length === 0) {
      return res.status(404).json({ message: "Payment not found" });
    }

    const payment = updateResult.rows[0];

    // If successful, link form to user
    if (status === "success") {
      const formCheck = await pool.query(
        "SELECT * FROM user_forms WHERE user_id = $1 AND form_id = $2",
        [payment.user_id, payment.form_id]
      );

      if (formCheck.rows.length === 0) {
        await pool.query(
          "INSERT INTO user_forms (user_id, form_id, payment_id) VALUES ($1, $2, $3)",
          [payment.user_id, payment.form_id, payment.id]
        );
      }
    }

    res.status(200).json({
      message: "Payment verified successfully",
      status,
      payment,
    });
  } catch (err) {
    console.error("Error verifying form payment:", err.message);
    res.status(500).json({ message: "Error verifying form payment" });
  }
});

/* -------------------- 🟢 GET USER'S PURCHASED FORMS -------------------- */
router.get("/my", authMiddleware, async (req, res) => {
  try {
    const result = await pool.query(
      `SELECT f.id AS form_id, f.name, f.description, f.price, uf.purchase_date
       FROM user_forms uf
       JOIN forms f ON uf.form_id = f.id
       WHERE uf.user_id = $1
       ORDER BY uf.purchase_date DESC`,
      [req.user.id]
    );

    res.status(200).json({ forms: result.rows });
  } catch (err) {
    console.error("Error fetching user forms:", err.message);
    res.status(500).json({ message: "Error fetching purchased forms" });
  }
});

export default router;
