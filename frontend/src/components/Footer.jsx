function Footer() {
  return (
    <footer id="footer" className="footer">
      <h2>Cartify.</h2>
      <p>Your favourite products, all in one place.</p>
      <p>© {new Date().getFullYear()} Cartify. All rights reserved.</p>
    </footer>
  );
}

export default Footer;