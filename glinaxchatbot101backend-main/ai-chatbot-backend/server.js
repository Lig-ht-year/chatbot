// server.js
import express from 'express';
import dotenv from 'dotenv';
import cors from 'cors';
import pool from './src/config/db.js' // our db connection
import authRoutes from './src/routes/auth.js';
import profileRoutes from './src/routes/profile.js';
import chatRoutes from './src/routes/chats.js';
import paymentRoutes from './src/routes/payments.js';
import formRoutes from './src/routes/forms.js';

dotenv.config();

const app = express();

app.use(cors({
  origin: "*",
  methods: ["PUT", "GET", "POST", "DELETE"],
  allowedHost: ["Content-Type", "Authorization"],
}))
app.use(express.json());
app.use(express.json({ limit: '10mb' }));
app.use(express.urlencoded({ extended: true }));

const PORT = process.env.PORT || 5000;

//Health check route
app.get('/health', (req, res) => {
  res.status(200).send('OK');
});

// Test route
app.get('/', (req, res) => {
  res.send('AI Chatbot Backend is running 🚀');
});


//Routes
app.use('/api/auth', authRoutes);
app.use('/api/profile', profileRoutes);
app.use('/api/chats', chatRoutes);
app.use('/api/payments', paymentRoutes);
app.use('/api/forms', formRoutes); // Assuming forms.js is integrated similarly


app.listen(PORT, () => {
  console.log(`Server started on http://localhost:${PORT}`);
});