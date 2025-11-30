import { pool } from "../db.js";
import axios from "axios";

// 🧩 Get all chats for logged-in user
export const getAllChats = async (req, res) => {
  try {
    const userId = req.user.id;
    const result = await pool.query(
      "SELECT id, title, created_at FROM chats WHERE user_id = $1 ORDER BY created_at DESC",
      [userId]
    );

    res.json(result.rows);
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: "Failed to fetch chats" });
  }
};

// 🧩 Create a new chat
export const createChat = async (req, res) => {
  try {
    const userId = req.user.id;
    const { title } = req.body;

    const result = await pool.query(
      "INSERT INTO chats (user_id, title) VALUES ($1, $2) RETURNING id, title, created_at",
      [userId, title || "New Chat"]
    );

    res.json(result.rows[0]);
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: "Failed to create chat" });
  }
};

// 🧩 Get messages in a specific chat
export const getChatMessages = async (req, res) => {
  try {
    const chatId = req.params.id;
    const userId = req.user.id;

    const result = await pool.query(
      "SELECT id, message, is_bot, created_at FROM messages WHERE chat_id = $1 AND user_id = $2 ORDER BY created_at ASC",
      [chatId, userId]
    );

    res.json(result.rows);
  } catch (error) {
    console.error(error);
    res.status(500).json({ message: "Failed to fetch messages" });
  }
};

// 🧩 Send message to RAG (Python backend)
export const sendMessageToRag = async (req, res) => {
  try {
    const { message, chat_id } = req.body;
    const userId = req.user.id;

    if (!message || !chat_id)
      return res.status(400).json({ message: "Message or chat_id missing" });

    // Save user message
    await pool.query(
      "INSERT INTO messages (user_id, chat_id, message, is_bot) VALUES ($1, $2, $3, $4)",
      [userId, chat_id, message, false]
    );

    // Send to RAG Python service
    const response = await axios.post("http://localhost:8000/respond", {
      conversation_id: chat_id,
      message,
    }, {
      headers: {
        "x-user-id": userId,
      },
    });

    const aiReply = response.data.reply;

    // Save bot message
    await pool.query(
      "INSERT INTO messages (user_id, chat_id, message, is_bot) VALUES ($1, $2, $3, $4)",
      [userId, chat_id, aiReply, true]
    );

    res.json({ reply: aiReply });
  } catch (error) {
    console.error("Error sending message:", error);
    res.status(500).json({ message: "Failed to send message" });
  }
};