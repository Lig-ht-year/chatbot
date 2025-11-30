// src/routes/profile.js
import express from 'express';
import authMiddleware from '../middleware/authMiddleware.js';
import pool from '../config/db.js';

const router = express.Router();

// Protected route to get the logged-in user's profile
router.get('/me', authMiddleware, async (req, res) => {
  try {
    // req.user comes from the token decoded in authMiddleware
    const userId = req.user.id;

    // Get the user from DB
    const result = await pool.query(
      'SELECT id, name, email FROM users WHERE id = $1',
      [userId]
    );

    if (result.rows.length === 0) {
      return res.status(404).json({ message: 'User not found' });
    }

    res.json(result.rows[0]);
  } catch (err) {
    console.error(err);
    res.status(500).json({ message: 'Server error' });
  }
});

// Update profile
router.put('/update', authMiddleware, async (req, res) => {
  const userId = req.user.id; // from JWT
  const { name, email, password } = req.body;

  try {
    // Build dynamic update query
    let fields = [];
    let values = [];
    let index = 1;

    if (name) {
      fields.push(`name = $${index++}`);
      values.push(name);
    }
    if (email) {
      fields.push(`email = $${index++}`);
      values.push(email);
    }
    if (password) {
      const hashed = await bcrypt.hash(password, 10);
      fields.push(`password_hash = $${index++}`);
      values.push(hashed);
    }

    if (fields.length === 0) {
      return res.status(400).json({ message: 'No fields to update' });
    }

    values.push(userId); // last value for WHERE
    const query = `
      UPDATE users
      SET ${fields.join(', ')}
      WHERE id = $${index}
      RETURNING id, name, email, created_at
    `;

    const result = await pool.query(query, values);
    res.json({ message: 'Profile updated', user: result.rows[0] });
  } catch (err) {
    console.error(err);
    res.status(500).json({ message: 'Server error' });
  }
});

export default router;