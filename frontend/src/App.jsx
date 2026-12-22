
import { useEffect, useState } from "react";
import { Routes, Route, Navigate } from "react-router-dom";

import API from "./services/api";

import Navbar from "./components/Navbar";
import ProductCard from "./components/ProductCard";
import Cart from "./components/Cart";
import Footer from "./components/Footer";
import Checkout from "./components/Checkout";
import Login from "./auth/Login";
import Register from "./auth/Register";
import Profile from "./auth/Profile";
import ProductDetails from "./components/ProductDetails";
import OrderSuccess from "./components/OrderSuccess";
import MyOrders from "./components/MyOrders";
import AdminOrders from "./components/AdminOrders";
import AdminCoupons from "./components/AdminCoupons";
import AboutCartify from "./components/AboutCartify";
import Chatbot from "./components/Chatbot";
import Wishlist from "./components/Wishlist";

import "./App.css";

// Category icons
function getCategoryIcon(categoryName) {
  const name = categoryName.toLowerCase();

  if (name.includes("electronic")) return "💻";
  if (name.includes("fashion") || name.includes("cloth")) return "👕";
  if (name.includes("footwear") || name.includes("shoe")) return "👟";
  if (name.includes("home") || name.includes("kitchen")) return "🏠";
  if (name.includes("beauty")) return "💄";
  if (name.includes("sport") || name.includes("fitness")) return "⚽";
  if (name.includes("book") || name.includes("stationery")) return "📚";
  if (name.includes("toy") || name.includes("game")) return "🎮";
  if (name.includes("accessor")) return "⌚";
  if (name.includes("furniture")) return "🛋️";

  return "🛍️";
}

function App() {
  const [isLoggedIn, setIsLoggedIn] = useState(
    Boolean(sessionStorage.getItem("access"))
  );

  const [isAdmin, setIsAdmin] = useState(false);

  // Prevent admin routes from redirecting before verification finishes
  const [isAdminChecking, setIsAdminChecking] = useState(
    Boolean(sessionStorage.getItem("access"))
  );

  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);

  // Wishlist state
  const [wishlistItems, setWishlistItems] = useState([]);

  const [search, setSearch] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [sortOrder, setSortOrder] = useState("default");

  // Pagination
  const [currentPage, setCurrentPage] = useState(1);
  const productsPerPage = 12;

  const [cart, setCart] = useState(() => {
    try {
      return JSON.parse(localStorage.getItem("cartify_cart")) || [];
    } catch {
      return [];
    }
  });

  const [showCart, setShowCart] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Newsletter state
  const [newsletterEmail, setNewsletterEmail] = useState("");
  const [newsletterMessage, setNewsletterMessage] = useState("");

  // Newsletter form submission
  const handleNewsletterSubmit = (e) => {
    e.preventDefault();

    if (!newsletterEmail.trim()) {
      setNewsletterMessage("Please enter your email address.");
      return;
    }

    setNewsletterMessage(
      "Thank you for subscribing! Newsletter storage will be connected soon."
    );

    setNewsletterEmail("");
  };

  // Reset pagination when filters or sorting change
  useEffect(() => {
    setCurrentPage(1);
  }, [search, selectedCategory, sortOrder]);

  // Check whether the logged-in user is an admin
  useEffect(() => {
    let isActive = true;

    const checkAdmin = async () => {
      if (!isLoggedIn) {
        setIsAdmin(false);
        setIsAdminChecking(false);
        return;
      }

      setIsAdminChecking(true);

      try {
        const response = await API.get("auth/profile/");

        if (isActive) {
          setIsAdmin(response.data.is_staff === true);
        }
      } catch (error) {
        console.error("Admin verification failed:", error);

        if (isActive) {
          setIsAdmin(false);
        }
      } finally {
        if (isActive) {
          setIsAdminChecking(false);
        }
      }
    };

    checkAdmin();

    return () => {
      isActive = false;
    };
  }, [isLoggedIn]);

  // Load wishlist for logged-in customer
  useEffect(() => {
    if (!isLoggedIn) {
      setWishlistItems([]);
      return;
    }

    const loadWishlist = async () => {
      try {
        const response = await API.get("wishlist/");
        const data = response.data;

        const wishlistData = Array.isArray(data)
          ? data
          : data.results || [];

        setWishlistItems(wishlistData);
      } catch (error) {
        console.error("Unable to load wishlist:", error);
        setWishlistItems([]);
      }
    };

    loadWishlist();
  }, [isLoggedIn]);

  // Login success
  const handleLoginSuccess = () => {
    setIsAdminChecking(true);
    setIsLoggedIn(true);
  };

  // Logout
  const handleLogout = () => {
    sessionStorage.removeItem("access");
    sessionStorage.removeItem("refresh");

    setIsLoggedIn(false);
    setIsAdmin(false);
    setIsAdminChecking(false);
    setWishlistItems([]);

    window.location.href = "/";
  };

  // Load products and categories
  useEffect(() => {
    Promise.all([
      API.get("products/"),
      API.get("categories/")
    ])
      .then(([productResponse, categoryResponse]) => {
        setProducts(productResponse.data);
        setCategories(categoryResponse.data);
        setLoading(false);
      })
      .catch((err) => {
        console.error(err);
        setError("Unable to load shopping data.");
        setLoading(false);
      });
  }, []);

  // Save cart in local storage
  useEffect(() => {
    localStorage.setItem("cartify_cart", JSON.stringify(cart));
  }, [cart]);

  // Add product to cart
  const addToCart = (product, quantity = 1) => {
    if (product.stock <= 0 || !product.is_available) {
      alert("This product is currently unavailable.");
      return;
    }

    setCart((previousCart) => {
      const existing = previousCart.find(
        (item) => item.id === product.id
      );

      const currentQuantity = existing ? existing.quantity : 0;

      const newQuantity = Math.min(
        currentQuantity + quantity,
        product.stock
      );

      if (existing) {
        return previousCart.map((item) =>
          item.id === product.id
            ? { ...item, quantity: newQuantity }
            : item
        );
      }

      return [
        ...previousCart,
        { ...product, quantity: newQuantity }
      ];
    });
  };

  // Add or remove product from wishlist
  const handleToggleWishlist = async (product) => {
    if (!isLoggedIn) {
      alert("Please login to use your wishlist.");
      return;
    }

    const existingItem = wishlistItems.find(
      (item) => item.product?.id === product.id
    );

    try {
      if (existingItem) {
        await API.delete(`wishlist/${existingItem.id}/`);

        setWishlistItems((previous) =>
          previous.filter(
            (item) => item.id !== existingItem.id
          )
        );
      } else {
        const response = await API.post("wishlist/", {
          product_id: product.id,
        });

        setWishlistItems((previous) => [
          ...previous,
          response.data,
        ]);
      }
    } catch (error) {
      console.error("Wishlist update failed:", error);

      alert(
        error.response?.data?.detail ||
        "Unable to update wishlist. Please try again."
      );
    }
  };

  // Update cart quantity
  const updateQuantity = (id, quantity) => {
    setCart((previousCart) =>
      previousCart.map((item) =>
        item.id === id
          ? {
              ...item,
              quantity: Math.max(
                1,
                Math.min(quantity, item.stock)
              )
            }
          : item
      )
    );
  };

  // Remove product from cart
  const removeFromCart = (id) => {
    setCart((previousCart) =>
      previousCart.filter((item) => item.id !== id)
    );
  };

  // Clear cart after successful order
  const handleOrderSuccess = () => {
    setCart([]);
    localStorage.removeItem("cartify_cart");
    setShowCart(false);
  };

  // Calculate cart count
  const cartCount = cart.reduce(
    (sum, item) => sum + item.quantity,
    0
  );

  // Check whether a product is in wishlist
  const isProductWishlisted = (productId) => {
    return wishlistItems.some(
      (item) => item.product?.id === productId
    );
  };

  // Search, category filtering and sorting
  const filteredProducts = products
    .filter((product) =>
      product.name.toLowerCase().includes(search.toLowerCase())
    )
    .filter((product) =>
      selectedCategory === "all"
        ? true
        : String(product.category) === selectedCategory
    )
    .sort((a, b) => {
      if (sortOrder === "low-high") {
        return Number(a.price) - Number(b.price);
      }

      if (sortOrder === "high-low") {
        return Number(b.price) - Number(a.price);
      }

      return 0;
    });

  // Pagination calculations
  const totalPages = Math.ceil(
    filteredProducts.length / productsPerPage
  );

  const startIndex = (currentPage - 1) * productsPerPage;
  const endIndex = startIndex + productsPerPage;

  const paginatedProducts = filteredProducts.slice(
    startIndex,
    endIndex
  );

  // Scroll to products
  const scrollToProducts = () => {
    document.getElementById("products")?.scrollIntoView({
      behavior: "smooth"
    });
  };

  // Navbar
  const navbar = (
    <Navbar
      cartCount={cartCount}
      wishlistCount={wishlistItems.length}
      onOpenCart={() => setShowCart(true)}
      isLoggedIn={isLoggedIn}
      isAdmin={isAdmin}
      onLogout={handleLogout}
    />
  );

  // Cart panel
  const cartPanel = showCart ? (
    <Cart
      cart={cart}
      onUpdateQuantity={updateQuantity}
      onRemove={removeFromCart}
      onClose={() => setShowCart(false)}
    />
  ) : null;

  // Admin route access
  const adminPage = (Component) => {
    if (isAdminChecking) {
      return <p className="admin-verification">Verifying admin access...</p>;
    }

    if (!isLoggedIn) {
      return <Navigate to="/login" replace />;
    }

    if (!isAdmin) {
      return <Navigate to="/" replace />;
    }

    return (
      <>
        {navbar}
        <Component />
        <Footer />
      </>
    );
  };

  return (
    <>
      <Routes>
        {/* HOME PAGE */}
        <Route
          path="/"
          element={
            <>
              {navbar}

              <main>
                {/* HERO SECTION */}
                <section className="hero-section">
                  <div className="hero-content">
                    <span className="hero-badge">
                      ✨ Your Everyday Shopping Destination
                    </span>

                    <h1>
                      Discover Products.
                      <br />
                      <span>Love Every Purchase.</span>
                    </h1>

                    <p>
                      Explore a wide collection of quality products
                      across electronics, fashion, home essentials
                      and more. Find what you love at prices you'll love.
                    </p>

                    <div className="hero-buttons">
                      <button
                        type="button"
                        className="shop-now-btn"
                        onClick={scrollToProducts}
                      >
                        Shop Now <span>→</span>
                      </button>

                      <button
                        type="button"
                        className="hero-explore-btn"
                        onClick={scrollToProducts}
                      >
                        Explore Collection
                      </button>
                    </div>

                    <div className="hero-highlights">
                      <div>
                        <strong>Wide</strong>
                        <span>Product Collection</span>
                      </div>

                      <div>
                        <strong>Easy</strong>
                        <span>Online Shopping</span>
                      </div>

                      <div>
                        <strong>Secure</strong>
                        <span>Checkout</span>
                      </div>
                    </div>
                  </div>

                  <div className="hero-visual">
                    <div className="hero-circle">
                      <div className="hero-shopping-icon">🛍️</div>
                    </div>

                    <div className="hero-floating-card hero-card-top">
                      <span>⚡</span>
                      <div>
                        <strong>Great Finds</strong>
                        <small>Explore something new</small>
                      </div>
                    </div>

                    <div className="hero-floating-card hero-card-bottom">
                      <span>🛒</span>
                      <div>
                        <strong>Happy Shopping</strong>
                        <small>Your cart is waiting</small>
                      </div>
                    </div>

                    <div className="hero-decoration hero-decoration-one"></div>
                    <div className="hero-decoration hero-decoration-two"></div>
                  </div>
                </section>

                {/* SHOP BY CATEGORY */}
                <section className="category-section">
                  <div className="category-heading">
                    <span>FIND YOUR FAVOURITES</span>
                    <h2>Shop by Category</h2>
                    <p>
                      Explore our collection and find exactly what you need.
                    </p>
                  </div>

                  <div className="category-grid">
                    {categories.map((category) => (
                      <button
                        type="button"
                        className={`category-card ${
                          selectedCategory === String(category.id)
                            ? "active-category"
                            : ""
                        }`}
                        key={category.id}
                        onClick={() => {
                          setSelectedCategory(String(category.id));
                          scrollToProducts();
                        }}
                      >
                        <div className="category-icon">
                          {getCategoryIcon(category.name)}
                        </div>

                        <h3>{category.name}</h3>

                        <span className="category-explore">
                          Explore →
                        </span>
                      </button>
                    ))}
                  </div>

                  <div className="category-view-all">
                    <button
                      type="button"
                      onClick={() => {
                        setSelectedCategory("all");
                        scrollToProducts();
                      }}
                    >
                      View All Products →
                    </button>
                  </div>
                </section>

                {/* FEATURED PRODUCTS */}
                {!loading && !error && products.length > 0 && (
                  <section className="featured-section">
                    <div className="featured-heading">
                      <span>HANDPICKED FOR YOU</span>
                      <h2>Featured Products</h2>
                      <p>
                        Explore some of our products from the Cartify collection.
                      </p>
                    </div>

                    <div className="products-grid">
                      {products
                        .filter(
                          (product) =>
                            product.is_available && product.stock > 0
                        )
                        .slice(0, 3)
                        .map((product) => (
                          <ProductCard
                            key={product.id}
                            product={product}
                            onAddToCart={addToCart}
                            isWishlisted={isProductWishlisted(product.id)}
                            onToggleWishlist={handleToggleWishlist}
                          />
                        ))}
                    </div>

                    <div className="featured-view-all">
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedCategory("all");
                          scrollToProducts();
                        }}
                      >
                        Explore All Products →
                      </button>
                    </div>
                  </section>
                )}

                {/* PROMOTIONAL BANNER */}
                <section className="promo-section">
                  <div className="promo-content">
                    <span className="promo-label">
                      THE CARTIFY COLLECTION
                    </span>

                    <h2>Make Every Purchase Count.</h2>

                    <p>
                      From everyday essentials to products you'll love,
                      discover something special at Cartify.
                    </p>

                    <button
                      type="button"
                      onClick={scrollToProducts}
                      className="promo-button"
                    >
                      Start Shopping →
                    </button>
                  </div>

                  <div className="promo-visual">
                    <div className="promo-circle">🛍️</div>

                    <span className="promo-decoration promo-decoration-one">
                      ✨
                    </span>

                    <span className="promo-decoration promo-decoration-two">
                      🎁
                    </span>
                  </div>
                </section>

                {/* OUR PRODUCTS */}
                <section id="products" className="products-section">
                  <div className="section-heading">
                    <h2>Our Products</h2>
                    <p>Explore our latest collection</p>
                  </div>

                  <div className="product-controls">
                    <input
                      type="text"
                      placeholder="Search products..."
                      value={search}
                      onChange={(e) => setSearch(e.target.value)}
                    />

                    <select
                      value={selectedCategory}
                      onChange={(e) => setSelectedCategory(e.target.value)}
                    >
                      <option value="all">All Categories</option>

                      {categories.map((category) => (
                        <option
                          key={category.id}
                          value={String(category.id)}
                        >
                          {category.name}
                        </option>
                      ))}
                    </select>

                    <select
                      value={sortOrder}
                      onChange={(e) => setSortOrder(e.target.value)}
                    >
                      <option value="default">Default Sorting</option>
                      <option value="low-high">Price: Low to High</option>
                      <option value="high-low">Price: High to Low</option>
                    </select>
                  </div>

                  {loading && <p>Loading products...</p>}

                  {error && (
                    <p className="error-message">{error}</p>
                  )}

                  {!loading && !error && (
                    <>
                      <div className="products-grid">
                        {paginatedProducts.length > 0 ? (
                          paginatedProducts.map((product) => (
                            <ProductCard
                              key={product.id}
                              product={product}
                              onAddToCart={addToCart}
                              isWishlisted={isProductWishlisted(product.id)}
                              onToggleWishlist={handleToggleWishlist}
                            />
                          ))
                        ) : (
                          <p>No products found.</p>
                        )}
                      </div>

                      {/* PAGINATION */}
                      {totalPages > 1 && (
                        <div className="pagination">
                          <button
                            type="button"
                            className="pagination-btn"
                            disabled={currentPage === 1}
                            onClick={() =>
                              setCurrentPage((page) => page - 1)
                            }
                          >
                            ← Previous
                          </button>

                          {Array.from(
                            { length: totalPages },
                            (_, index) => index + 1
                          ).map((page) => (
                            <button
                              type="button"
                              key={page}
                              className={`pagination-number ${
                                currentPage === page ? "active-page" : ""
                              }`}
                              onClick={() => setCurrentPage(page)}
                              aria-current={
                                currentPage === page ? "page" : undefined
                              }
                            >
                              {page}
                            </button>
                          ))}

                          <button
                            type="button"
                            className="pagination-btn"
                            disabled={currentPage === totalPages}
                            onClick={() =>
                              setCurrentPage((page) => page + 1)
                            }
                          >
                            Next →
                          </button>
                        </div>
                      )}

                      {filteredProducts.length > 0 && (
                        <p className="pagination-info">
                          Showing {startIndex + 1}–
                          {Math.min(endIndex, filteredProducts.length)} of{" "}
                          {filteredProducts.length} products
                        </p>
                      )}
                    </>
                  )}
                </section>

                {/* NEWSLETTER SECTION */}
                <section className="newsletter-section">
                  <div className="newsletter-content">
                    <span>STAY CONNECTED WITH CARTIFY</span>

                    <h2>Good Finds, Straight to Your Inbox.</h2>

                    <p>
                      Subscribe to receive updates about new arrivals,
                      shopping inspiration and special offers.
                    </p>

                    <form
                      className="newsletter-form"
                      onSubmit={handleNewsletterSubmit}
                    >
                      <input
                        type="email"
                        placeholder="Enter your email address"
                        value={newsletterEmail}
                        onChange={(e) => {
                          setNewsletterEmail(e.target.value);
                          setNewsletterMessage("");
                        }}
                        required
                      />

                      <button type="submit">Subscribe</button>
                    </form>

                    {newsletterMessage && (
                      <p className="newsletter-message" role="status">
                        {newsletterMessage}
                      </p>
                    )}

                    <small>
                      No spam. Just updates from Cartify.
                    </small>
                  </div>
                </section>
              </main>

              {cartPanel}
              <AboutCartify />
              <Footer />
            </>
          }
        />

        {/* LOGIN PAGE */}
        <Route
          path="/login"
          element={
            <>
              {navbar}
              <Login onLoginSuccess={handleLoginSuccess} />
              {cartPanel}
              <Footer />
            </>
          }
        />

        {/* REGISTER PAGE */}
        <Route
          path="/register"
          element={
            <>
              {navbar}
              <Register />
              {cartPanel}
              <Footer />
            </>
          }
        />

        {/* PROFILE PAGE */}
        <Route
          path="/profile"
          element={
            isLoggedIn ? (
              <>
                {navbar}
                <Profile />
                {cartPanel}
                <Footer />
              </>
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />

        {/* PRODUCT DETAILS PAGE */}
        <Route
          path="/product/:id"
          element={
            <>
              {navbar}
              <ProductDetails onAddToCart={addToCart} />
              {cartPanel}
              <Footer />
            </>
          }
        />

        {/* CHECKOUT PAGE */}
        <Route
          path="/checkout"
          element={
            isLoggedIn ? (
              <>
                {navbar}
                <Checkout
                  cart={cart}
                  onOrderSuccess={handleOrderSuccess}
                />
                <Footer />
              </>
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />

        {/* ORDER SUCCESS PAGE */}
        <Route
          path="/order-success/:id"
          element={
            isLoggedIn ? (
              <>
                {navbar}
                <OrderSuccess />
                <Footer />
              </>
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />

        {/* MY ORDERS PAGE */}
        <Route
          path="/my-orders"
          element={
            isLoggedIn ? (
              <>
                {navbar}
                <MyOrders />
                {cartPanel}
                <Footer />
              </>
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />

        {/* ADMIN ORDERS PAGE */}
        <Route
          path="/admin-orders"
          element={adminPage(AdminOrders)}
        />

        {/* ADMIN COUPONS PAGE */}
        <Route
          path="/admin-coupons"
          element={adminPage(AdminCoupons)}
        />

        {/* WISHLIST PAGE */}
        <Route
          path="/wishlist"
          element={
            isLoggedIn ? (
              <>
                {navbar}
                <Wishlist
                  onAddToCart={addToCart}
                  onWishlistChange={setWishlistItems}
                />
                {cartPanel}
                <Footer />
              </>
            ) : (
              <Navigate to="/login" replace />
            )
          }
        />
      </Routes>

      {/* GLOBAL AI SHOPPING CHATBOT */}
      <Chatbot onAddToCart={addToCart} />
    </>
  );
}

export default App;
