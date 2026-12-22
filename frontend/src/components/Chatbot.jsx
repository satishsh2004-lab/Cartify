
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import API from "../services/api";
import "./Chatbot.css";

const CHAT_STORAGE_KEY = "cartify_chat_history";

const welcomeMessage = {
  role: "bot",
  text: "Hi! 👋 Welcome to Cartify! I'm your AI Shopping Assistant. Tell me what you're looking for, your budget, or your preferences. I'll help you find the perfect products!",
};

// Load saved conversation from localStorage
function getInitialMessages() {
  try {
    const savedMessages = localStorage.getItem(CHAT_STORAGE_KEY);

    if (savedMessages) {
      const parsedMessages = JSON.parse(savedMessages);

      if (Array.isArray(parsedMessages) && parsedMessages.length > 0) {
        return parsedMessages;
      }
    }
  } catch (error) {
    console.error("Could not load chat history:", error);
  }

  return [welcomeMessage];
}

function Chatbot({ onAddToCart }) {
  const [isOpen, setIsOpen] = useState(false);
  const [message, setMessage] = useState("");
  const [loading, setLoading] = useState(false);

  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const [messages, setMessages] = useState(getInitialMessages);

  // Save conversation whenever messages change
  useEffect(() => {
    try {
      // Keep the latest 100 messages
      localStorage.setItem(
        CHAT_STORAGE_KEY,
        JSON.stringify(messages.slice(-100))
      );
    } catch (error) {
      console.error("Could not save chat history:", error);
    }
  }, [messages]);

  // Automatically scroll to latest message
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "end",
    });
  }, [messages, loading]);

  // Focus input when chatbot opens
  useEffect(() => {
    if (isOpen) {
      const timer = setTimeout(() => {
        inputRef.current?.focus();
      }, 250);

      return () => clearTimeout(timer);
    }
  }, [isOpen]);

  const sendMessage = async (e, suggestedMessage) => {
    e?.preventDefault();

    const userMessage = (suggestedMessage || message).trim();

    if (!userMessage || loading) return;

    setMessages((prev) => [
      ...prev,
      { role: "user", text: userMessage },
    ]);

    setMessage("");
    setLoading(true);

    try {
      const response = await API.post("chatbot/", {
        message: userMessage,
      });

      setMessages((prev) => [
        ...prev,
        {
          role: "bot",
          text: response.data.reply,
          products: response.data.products || [],
        },
      ]);
    } catch (error) {
      console.error("Chatbot error:", error);

      setMessages((prev) => [
        ...prev,
        {
          role: "bot",
          text:
            error.response?.data?.error ||
            "Sorry, something went wrong. Please try again.",
        },
      ]);
    } finally {
      setLoading(false);
    }
  };

  const suggestions = [
    "Suggest products under ₹500",
    "Show me electronics",
    "Recommend a gift",
  ];

  return (
    <div className="cartify-chatbot">

      {isOpen && (
        <div className="chatbot-window">

          {/* Header */}
          <div className="chatbot-header">
            <div className="chatbot-header-info">
              <div className="chatbot-avatar">🤖</div>

              <div className="chatbot-header-text">
                <h3>Cartify AI</h3>
                <span>
                  <span className="chatbot-online-dot"></span>
                  Online · Shopping Assistant
                </span>
              </div>
            </div>

            <button
              type="button"
              className="chatbot-close"
              onClick={() => setIsOpen(false)}
              aria-label="Close chatbot"
            >
              ✕
            </button>
          </div>

          {/* Messages */}
          <div className="chatbot-messages" aria-live="polite">

            <div className="chatbot-date-label">
              Your personal shopping assistant
            </div>

            {messages.map((item, index) => (
              <div
                key={index}
                className={`chat-message ${item.role}`}
              >
                {item.role === "bot" && (
                  <div className="chat-message-avatar">🤖</div>
                )}

                <div className="chat-message-content">
                  <div className="chat-bubble">
                    {item.text}
                  </div>

                  {/* Product Recommendations */}
                  {item.products?.length > 0 && (
                    <div className="chatbot-products">
                      <div className="chatbot-products-heading">
                        Recommended for you
                      </div>

                      {item.products.map((product) => (
                        <div
                          className="chatbot-product-card"
                          key={product.id}
                        >
                          <div className="chatbot-product-image">
                            {product.image_url || product.image ? (
                              <img
                                src={product.image_url || product.image}
                                alt={product.name}
                                loading="lazy"
                              />
                            ) : (
                              <div className="chatbot-product-placeholder">
                                🛍️
                              </div>
                            )}
                          </div>

                          <div className="chatbot-product-info">
                            <h4>{product.name}</h4>

                            <p>{product.category}</p>

                            <strong>
                              ₹{Number(product.price).toLocaleString("en-IN")}
                            </strong>

                            <div className="chatbot-product-actions">
                              <Link to={`/product/${product.id}`}>
                                View Product
                              </Link>

                              <button
                                type="button"
                                onClick={() =>
                                  onAddToCart({
                                    ...product,
                                    is_available: true,
                                  })
                                }
                              >
                                + Add to Cart
                              </button>
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ))}

            {/* Suggested Prompts */}
            {messages.length === 1 && !loading && (
              <div className="chatbot-suggestions">
                <p>Try asking me:</p>

                {suggestions.map((suggestion) => (
                  <button
                    type="button"
                    key={suggestion}
                    onClick={() => sendMessage(null, suggestion)}
                  >
                    {suggestion}
                    <span>→</span>
                  </button>
                ))}
              </div>
            )}

            {/* Typing Indicator */}
            {loading && (
              <div className="chat-message bot">
                <div className="chat-message-avatar">🤖</div>

                <div className="chatbot-typing">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <form
            className="chatbot-input"
            onSubmit={sendMessage}
          >
            <input
              ref={inputRef}
              type="text"
              placeholder="Ask me to find a product..."
              value={message}
              onChange={(e) => setMessage(e.target.value)}
              disabled={loading}
              aria-label="Type your shopping question"
            />

            <button
              type="submit"
              disabled={loading || !message.trim()}
              aria-label="Send message"
            >
              ➤
            </button>
          </form>

          <div className="chatbot-footer">
            Powered by Cartify AI
          </div>
        </div>
      )}

      {/* Floating Button */}
      <button
        type="button"
        className={`chatbot-toggle ${isOpen ? "active" : ""}`}
        onClick={() => setIsOpen((prev) => !prev)}
        aria-label={
          isOpen ? "Close shopping assistant" : "Open shopping assistant"
        }
        title="Chat with Cartify AI"
      >
        {isOpen ? "✕" : "🤖"}
        {!isOpen && <span className="chatbot-toggle-dot"></span>}
      </button>
    </div>
  );
}

export default Chatbot;
