## Tagline: `Don't guess. Get it sorted.`

A short, memorable 3-word tagline that addresses the core recycling confusion problem and delivers a clear call to action.

## Thumbnail Files

Created three versions of the 1800×1200px (3:2 ratio) thumbnail:

| Format | File | Size | Use Case |
|--------|------|------|----------|
| SVG | `assets/thumbnail.svg` | 3.7 KB | Edit-friendly, lossless |
| PNG | `assets/thumbnail.png` | 93 KB | Web preview, transparency |
| JPG | `assets/thumbnail.jpg` | 44 KB | Primary hackathon submission |

### Design Elements

- **Background gradient** from cyan-blue (#0ea5e9 to #0891b2)
- **Glowing particles** scattered across the canvas
- **Central circular arrow motif** representing the sorting/recycling cycle
- **Tagline text** in bold white: "Don't guess. Get it sorted."
- **Project name** below: "SortSage — Agentic Sorting Concierge"
- **Floating tech icons** (Y, DB, phone) as subtle visual cues

### Why These Choices

- **3:2 ratio** matches typical hackathon submission requirements
- **Cyan-blue gradient** evokes technology, clarity, and the clean/recycling theme
- **Circular arrow motif** visually communicates the recycling/sorting concept
- **White bold tagline** ensures readability against the dark background
- **JPG format** (44KB) is web-optimized and ready for immediate use

### Conversion

To regenerate JPG from SVG:
```bash
# Using ffmpeg (Windows)
ffmpeg -i args/thumbnail.svg -q:v 2 args/thumbnail.jpg

# Using ImageMagick
convert args/thumbnail.svg args/thumbnail.jpg
```