
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import API from "../services/api";

function Wishlist({ onAddToCart, onWishlistChange }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);

  const loadWishlist = async () => {
    try {
      const response = await API.get("wishlist/");
      const data = response.data;

      const wishlistData = Array.isArray(data)
        ? data
        : data.results || [];

      setItems(wishlistData);

      // Synchronize Navbar count
      onWishlistChange?.(wishlistData);
    } catch (error) {
      console.error("Wishlist loading failed:", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadWishlist();
  }, []);

  // Remove product from wishlist
  const removeItem = async (id) => {
    try {
      await API.delete(`wishlist/${id}/`);

      // Update Wishlist page
      setItems((previous) => {
        const updatedItems = previous.filter(
          (item) => item.id !== id
        );

        // Update Navbar count
        onWishlistChange?.(updatedItems);

        return updatedItems;
      });
    } catch (error) {
      console.error("Unable to remove wishlist item:", error);
      alert("Unable to remove product.");
    }
  };

  if (loading) {
    return <p className="wishlist-loading">Loading Wishlist...</p>;
  }

  return (
    <section className="wishlist-page">
      <div className="wishlist-heading">
        <span>YOUR SAVED COLLECTION</span>
        <h1>My Wishlist <span>♥</span></h1>
        <p>{items.length} saved product(s)</p>
      </div>

      {items.length === 0 ? (
        <div className="wishlist-empty">
          <div>♡</div>
          <h2>Your Wishlist is Empty</h2>
          <p>Save your favourite products and find them here.</p>

          <Link to="/" className="wishlist-shop-btn">
            Explore Products
          </Link>
        </div>
      ) : (
        <div className="wishlist-grid">
          {items.map((item) => {
            const product = item.product;
            const image = product.image_url || product.image;

            const available =
              product.is_available && product.stock > 0;

            return (
              <div className="wishlist-card" key={item.id}>
                <Link to={`/product/${product.id}`}>
                  <div className="wishlist-image">
                    {image ? (
                      <img src={image} alt={product.name} />
                    ) : (
                      <span>🛍️</span>
                    )}
                  </div>
                </Link>

                <div className="wishlist-card-content">
                  <h3>{product.name}</h3>

                  <h2>
                    ₹{Number(product.price).toLocaleString("en-IN")}
                  </h2>

                  <p>
                    {available ? "In Stock" : "Out of Stock"}
                  </p>

                  <button
                    type="button"
                    className="wishlist-cart-btn"
                    disabled={!available}
                    onClick={() => onAddToCart(product)}
                  >
                    Add to Cart
                  </button>

                  <button
                    type="button"
                    className="wishlist-remove-btn"
                    onClick={() => removeItem(item.id)}
                  >
                    ♥ Remove
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </section>
  );
}

export default Wishlist;
