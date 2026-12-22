
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import API from "../services/api";

function Profile() {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    API.get("auth/profile/")
      .then((response) => {
        setUser(response.data);
      })
      .catch((err) => {
        console.error(err);
        setError("Unable to load your profile. Please log in again.");
      })
      .finally(() => {
        setLoading(false);
      });
  }, []);

  if (loading) {
    return (
      <div className="profile-page">
        <div className="profile-status">Loading your profile...</div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="profile-page">
        <div className="profile-status profile-error">
          <h2>Profile unavailable</h2>
          <p>{error}</p>
          <Link to="/login" className="profile-action">
            Go to Login
          </Link>
        </div>
      </div>
    );
  }

  const initial = user?.username?.charAt(0)?.toUpperCase() || "U";

  return (
    <main className="profile-page">
      <div className="profile-wrapper">

        <div className="profile-heading">
          <span className="profile-eyebrow">MY ACCOUNT</span>
          <h1>My Profile</h1>
          <p>Manage your account information and shopping activities.</p>
        </div>

        <section className="profile-content">

          <div className="profile-user-header">
            <div className="profile-avatar">{initial}</div>

            <div className="profile-user-intro">
              <h2>Hello, {user.username}!</h2>
              <p>Welcome back to Cartify.</p>
            </div>
          </div>

          <div className="profile-divider"></div>

          <h3 className="profile-section-title">
            Account Information
          </h3>

          <div className="profile-details">

            <div className="profile-detail">
              <span className="profile-detail-icon">🆔</span>
              <div>
                <span className="profile-label">User ID</span>
                <strong>{user.id}</strong>
              </div>
            </div>

            <div className="profile-detail">
              <span className="profile-detail-icon">👤</span>
              <div>
                <span className="profile-label">Username</span>
                <strong>{user.username}</strong>
              </div>
            </div>

            <div className="profile-detail">
              <span className="profile-detail-icon">✉️</span>
              <div>
                <span className="profile-label">Email Address</span>
                <strong>{user.email || "Not provided"}</strong>
              </div>
            </div>

          </div>

          <div className="profile-divider"></div>

          <div className="profile-footer">
            <div>
              <h3>Ready to explore?</h3>
              <p>Discover products and enjoy shopping with Cartify.</p>
            </div>

            <Link to="/products" className="profile-action">
              Explore Products →
            </Link>
          </div>

        </section>

        <p className="profile-note">
          Thank you for being part of Cartify!
        </p>

      </div>
    </main>
  );
}

export default Profile;
