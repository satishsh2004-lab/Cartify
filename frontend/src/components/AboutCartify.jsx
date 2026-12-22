
import { useState } from "react";
import "./AboutCartify.css";

const technologyGroups = [
  {
    title: "Frontend Development",
    icon: "🎨",
    technologies: [
      "React.js",
      "Vite",
      "JavaScript",
      "HTML5",
      "CSS3",
      "Axios",
      "React Router"
    ]
  },
  {
    title: "Backend Development",
    icon: "⚙️",
    technologies: [
      "Python",
      "Django",
      "Django REST Framework",
      "REST API",
      "JWT Authentication"
    ]
  },
  {
    title: "Database & Integrations",
    icon: "🗄️",
    technologies: [
      "MySQL",
      "Google Gemini API",
      "Unsplash API",
      "Razorpay Test Integration"
    ]
  },
  {
    title: "Development Tools",
    icon: "🛠️",
    technologies: [
      "Visual Studio Code",
      "Git",
      "GitHub",
      "Postman"
    ]
  }
];

const features = [
  "User registration and secure login",
  "Product browsing and category filtering",
  "Product search and price sorting",
  "Shopping cart and quantity management",
  "Checkout and order placement",
  "Order history and order status tracking",
  "Admin order management dashboard",
  "AI-powered shopping assistant using Google Gemini",
  "Personalized product recommendations based on customer requirements",
  "Product suggestions based on budget and preferences",
  "Product cards with images, prices, and details in chatbot",
  "Direct product navigation and Add to Cart from chatbot",
  "Responsive design for mobile and desktop"
];

function AboutCartify() {
  const [isOpen, setIsOpen] = useState(false);

  const closePanel = () => setIsOpen(false);

  return (
    <div className="about-cartify-widget">
      {isOpen && (
        <div
          className="about-cartify-card"
          role="dialog"
          aria-modal="false"
          aria-labelledby="about-cartify-title"
        >
          <div className="about-cartify-header">
            <div>
              <span className="about-eyebrow">PROJECT OVERVIEW</span>
              <h2 id="about-cartify-title">About Cartify</h2>
              <p className="about-header-subtitle">
                An AI-Integrated Full-Stack E-Commerce Web Application
              </p>
            </div>

            <button
              type="button"
              className="about-close-btn"
              onClick={closePanel}
              aria-label="Close About Cartify"
            >
              ×
            </button>
          </div>

          <div className="about-cartify-content">
            {/* PROJECT INTRODUCTION */}
            <section className="about-intro">
              <div className="about-intro-icon">🛍️</div>
              <h3>Discover. Shop. Enjoy.</h3>

              <p>
                Cartify is an AI-integrated, full-stack e-commerce
                web application developed to provide customers with
                a simple, convenient, and user-friendly online
                shopping experience.
              </p>

              <p>
                Customers can explore products, search for items,
                filter by categories, manage their shopping cart,
                place orders, and track purchases. The application
                also includes secure user authentication and an
                admin interface for managing customer orders.
              </p>

              <p>
                Cartify goes beyond traditional online shopping
                with an integrated AI Shopping Assistant powered
                by Google Gemini. It helps customers discover
                suitable products through natural-language
                conversations and product recommendations.
              </p>
            </section>

            {/* AI CHATBOT SECTION */}
            <section className="about-ai-section">
                <div className="about-ai-card">
                    <div className="about-ai-icon">🤖</div>

                    <h3>AI-Powered Shopping Experience</h3>

                    <p>
                        Cartify integrates Google's Gemini AI to deliver an intelligent
                        and interactive shopping experience. The AI Shopping Assistant
                        understands customer queries, analyzes shopping preferences, and
                        recommends relevant products from the available product catalogue.
                    </p>

                    <div className="about-ai-features">
                        <div>
                            <h4>💬 Natural Language Interaction</h4>
                            <p>
                                Customers can communicate naturally with the assistant to
                                find products without manually browsing through multiple categories.
                            </p>
                        </div>

                        <div>
                            <h4>🎯 Smart Product Recommendations</h4>
                            <p>
                                Suggests relevant products based on customer requirements,
                                product preferences, and available catalogue information.
                            </p>
                        </div>

      <div>
        <h4>💰 Budget-Based Suggestions</h4>
        <p>
          Helps customers discover suitable products according to
          their specified budget and shopping needs.
        </p>
      </div>

      <div>
        <h4>🛒 Seamless Shopping Integration</h4>
        <p>
          Customers can view recommended products, explore product
          details, and add items directly to their shopping cart.
        </p>
      </div>
    </div>

    <div className="about-ai-powered">
      <strong>Powered by Google Gemini AI</strong>
      <span>
        Intelligent assistance integrated with Cartify's product
        catalogue for a smarter and more convenient shopping journey.
      </span>
    </div>
  </div>
</section>

            {/* KEY FEATURES */}
            <section className="about-section">
              <h3><span>✨</span> Key Features</h3>

              <div className="about-feature-grid">
                {features.map((feature) => (
                  <div className="about-feature-item" key={feature}>
                    <span className="about-check">✓</span>
                    <span>{feature}</span>
                  </div>
                ))}
              </div>
            </section>

            {/* TECHNOLOGIES */}
            <section className="about-section">
              <h3><span>💻</span> Technologies Used</h3>

              {technologyGroups.map((group) => (
                <div className="about-tech-group" key={group.title}>
                  <h4>
                    <span>{group.icon}</span>
                    {group.title}
                  </h4>

                  <div className="about-tech-list">
                    {group.technologies.map((technology) => (
                      <span className="about-tech-badge" key={technology}>
                        {technology}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </section>

            {/* APPLICATION ARCHITECTURE */}
            <section className="about-section">
              <h3><span>🏗️</span> How Cartify Works</h3>

              <div className="about-architecture">
                <div className="about-architecture-item">
                  <strong>01. Frontend</strong>
                  <p>
                    React provides the user interface and handles
                    customer interactions, product browsing,
                    shopping cart, and chatbot interface.
                  </p>
                </div>

                <div className="about-architecture-arrow">↓</div>

                <div className="about-architecture-item">
                  <strong>02. Backend</strong>
                  <p>
                    Django REST APIs handle application requests,
                    authentication, product information, orders,
                    and communication with the AI assistant.
                  </p>
                </div>

                <div className="about-architecture-arrow">↓</div>

                <div className="about-architecture-item">
                  <strong>03. Database</strong>
                  <p>
                    MySQL stores application data, including
                    products, categories, users, and orders.
                  </p>
                </div>

                <div className="about-architecture-arrow">↓</div>

                <div className="about-architecture-item">
                  <strong>04. AI Integration</strong>
                  <p>
                    Google Gemini API processes customer
                    shopping requests and recommends suitable
                    products from the available Cartify catalogue.
                  </p>
                </div>
              </div>
            </section>

            {/* PROJECT OBJECTIVE */}
            <section className="about-purpose">
              <h3>🎯 Project Objective</h3>

              <p>
                Cartify demonstrates the development of a complete
                e-commerce application by combining modern frontend
                technologies, backend development, database
                management, API integration, authentication,
                order processing, and generative AI.
              </p>

              <p>
                The main objective is to improve the online shopping
                experience by combining traditional e-commerce
                functionality with an AI-powered assistant that
                helps customers make informed product choices.
              </p>
            </section>

            <p className="about-disclaimer">
              Note: Razorpay is configured for test integration
              and does not represent a live payment service.
            </p>
          </div>

          <div className="about-cartify-bottom">
            <span>🛍️ Cartify</span>
            <span>AI-Integrated Full-Stack E-Commerce Project</span>
          </div>
        </div>
      )}

      <button
        type="button"
        className="about-cartify-toggle"
        onClick={() => setIsOpen((open) => !open)}
        aria-expanded={isOpen}
        aria-controls="about-cartify-panel"
      >
        <span className="about-toggle-icon">ⓘ</span>
        About Cartify
      </button>
    </div>
  );
}

export default AboutCartify;
