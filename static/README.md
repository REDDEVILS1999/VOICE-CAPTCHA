# Static Files Directory

This directory contains static files (images, CSS, JavaScript) that are served by the FastAPI application.

## How to Add Images

1. Place your image files (PNG, JPG, GIF, SVG, etc.) in this `static/` directory
2. Access them in your HTML or from the web using URLs like:
   - `http://localhost:8000/static/your-image.png`
   - `http://localhost:8000/static/logo.jpg`

## Example Usage in HTML

```html
<!-- In your HTML files -->
<img src="/static/logo.png" alt="Logo">
<img src="/static/banner.jpg" alt="Banner">
```

## Example Usage in CSS

```css
/* In your CSS files */
.background {
  background-image: url('/static/background.jpg');
}
```

## Supported File Types

- Images: PNG, JPG, JPEG, GIF, SVG, WebP
- CSS files
- JavaScript files
- Other static assets

The FastAPI application will automatically serve any files placed in this directory at the `/static/` URL path.
