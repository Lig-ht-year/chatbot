import express from "express";
import multer from "multer";
import fs from "fs";
import FormData from "form-data";
import fetch from "node-fetch";
import pool from "../config/db.js";
import authMiddleware from "../middleware/authMiddleware.js";

const router = express.Router();

// Multer setup for file uploads
const upload = multer({ dest: "uploads/" });

// Python RAG endpoint
const AI_SERVICE_URL = process.env.AI_SERVICE_URL || "http://127.0.0.1:8000/respond";

/**
 *  Start a new conversation
 */
router.post("/", authMiddleware, async (req, res) => {
  try {
    const { title } = req.body;
    const userId = req.user.id;

    const result = await pool.query(
      "INSERT INTO conversations (user_id, title) VALUES ($1, $2) RETURNING *",
      [userId, title || "New Conversation"]
    );

    res.status(201).json({ conversation: result.rows[0] });
  } catch (err) {
    console.error("❌ Error creating conversation:", err);
    res.status(500).json({ message: "Failed to start new conversation" });
  }
});

/**
 *  Send a message (or file) and get AI response
 */
router.post(
  "/respond",
  authMiddleware,
  upload.single("file"),
  async (req, res) => {
    const { message, conversation_id } = req.body;
    const file = req.file;
    const userId = req.user.id;

    if (!message && !file)
      return res.status(400).json({ message: "Provide either a message or a file" });

    try {
      const convoCheck = await pool.query(
        "SELECT * FROM conversations WHERE id = $1 AND user_id = $2",
        [conversation_id, userId]
      );
      if (convoCheck.rows.length === 0)
        return res.status(403).json({ message: "Invalid or unauthorized conversation" });

      let aiResponse;

      if (file) {
        const formData = new FormData();
        formData.append("conversation_id", conversation_id);
        formData.append("message", message || "");
        formData.append("file", fs.createReadStream(file.path));

        aiResponse = await fetch(`${AI_SERVICE_URL}`, {
          method: "POST",
          headers: { "x-user-id": userId.toString() },
          body: formData,
        });

        fs.unlinkSync(file.path);
      } else {
        aiResponse = await fetch(`${AI_SERVICE_URL}`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "x-user-id": userId.toString(),
          },
          body: JSON.stringify({ conversation_id, message }),
        });
      }

      // Safely handle text or JSON replies
      const aiResponseText = await aiResponse.text();
      let data;
      try {
        data = JSON.parse(aiResponseText);
      } catch {
        data = { reply: aiResponseText };
      }

      const aiMessage = data.reply || "Sorry, I couldn’t process that.";

      // Save messages
      if (message) {
        await pool.query(
          "INSERT INTO chats (user_id, conversation_id, message, is_bot) VALUES ($1, $2, $3, $4)",
          [userId, conversation_id, message, false]
        );
      }

      if (file) {
        await pool.query(
          "INSERT INTO chats (user_id, conversation_id, message, is_bot) VALUES ($1, $2, $3, $4)",
          [userId, conversation_id, `📎 Uploaded file: ${file.originalname}`, false]
        );
      }

      await pool.query(
        "INSERT INTO chats (user_id, conversation_id, message, is_bot) VALUES ($1, $2, $3, $4)",
        [userId, conversation_id, aiMessage, true]
      );

      res.json({ reply: aiMessage });
    } catch (err) {
      console.error("❌ Chat error:", err);
      res.status(500).json({ message: "Server error" });
    }
  }
);


/**
 * Get all user conversations
 */
router.get("/user/all", authMiddleware, async (req, res) => {
  try {
    const userId = req.user.id;
    const result = await pool.query(
      "SELECT * FROM conversations WHERE user_id = $1 ORDER BY created_at DESC",
      [userId]
    );
    res.json({ conversations: result.rows });
  } catch (err) {
    console.error("❌ Error fetching conversations:", err);
    res.status(500).json({ message: "Server error" });
  }
});

/**
 *  Get paginated chat history
 */
router.get("/:conversation_id", authMiddleware, async (req, res) => {
  try {
    const userId = req.user.id;
    const { conversation_id } = req.params;
    const page = parseInt(req.query.page) || 1;
    const limit = parseInt(req.query.limit) || 20;
    const offset = (page - 1) * limit;

    const countRes = await pool.query(
      "SELECT COUNT(*) FROM chats WHERE user_id = $1 AND conversation_id = $2",
      [userId, conversation_id]
    );
    const total = parseInt(countRes.rows[0].count);

    const chatsRes = await pool.query(
      "SELECT * FROM chats WHERE user_id = $1 AND conversation_id = $2 ORDER BY created_at ASC LIMIT $3 OFFSET $4",
      [userId, conversation_id, limit, offset]
    );

    res.json({
      page,
      limit,
      total,
      totalPages: Math.ceil(total / limit),
      chats: chatsRes.rows,
    });
  } catch (err) {
    console.error("❌ Error fetching chat history:", err);
    res.status(500).json({ message: "Server error" });
  }
});

/**
 *  Clear chat history
 */
router.delete("/:conversation_id/clear", authMiddleware, async (req, res) => {
  try {
    const userId = req.user.id;
    const { conversation_id } = req.params;

    await pool.query(
      "DELETE FROM chats WHERE user_id = $1 AND conversation_id = $2",
      [userId, conversation_id]
    );

    res.json({ message: "Chat history cleared successfully" });
  } catch (err) {
    console.error("❌ Error clearing chats:", err);
    res.status(500).json({ message: "Server error" });
  }
});

export default router;