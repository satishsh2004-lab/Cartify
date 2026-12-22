
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";

function Navbar({
  cartCount,
  wishlistCount,
  onOpenCart,
  isLoggedIn,
  isAdmin,
  onLogout
}) {
  const [isDarkMode, setIsDarkMode] = useState(
    () => localStorage.getItem("cartify-theme") === "dark"
  );

  useEffect(() => {
    const theme = isDarkMode ? "dark" : "light";

    document.documentElement.setAttribute("data-theme", theme);
    localStorage.setItem("cartify-theme", theme);
  }, [isDarkMode]);

  return (
    <nav className="navbar">
      <Link to="/" className="logo">
        Cartify.
      </Link>

      <div className="nav-links">
        <Link to="/">Home</Link>

        <a href="/#products">Products</a>

        {isLoggedIn && (
          <>
            <Link to="/wishlist" className="wishlist-nav-link">
              ❤️ Wishlist ({wishlistCount || 0})
            </Link>

            <Link to="/my-orders" className="my-orders-btn">
              📦 My Orders
            </Link>

            <Link to="/profile">👤 Profile</Link>
          </>
        )}

        {isLoggedIn && isAdmin && (
          <Link to="/admin-orders">Admin Dashboard</Link>
        )}

        {isLoggedIn ? (
          <button type="button" onClick={onLogout}>
            Logout
          </button>
        ) : (
          <>
            <Link to="/login">Login</Link>
            <Link to="/register">Register</Link>
          </>
        )}

        <button
          type="button"
          className="theme-toggle"
          onClick={() => setIsDarkMode((prev) => !prev)}
          aria-label={
            isDarkMode ? "Switch to light mode" : "Switch to dark mode"
          }
          title={
            isDarkMode ? "Switch to light mode" : "Switch to dark mode"
          }
        >
          {isDarkMode ? "☀️" : "🌙"}
        </button>

        <button
          type="button"
          className="cart-button"
          onClick={onOpenCart}
        >
          🛒 Cart ({cartCount})
        </button>
      </div>
    </nav>
  );
}

export default Navbar;
