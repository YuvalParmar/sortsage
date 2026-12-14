# SortSage Demo Video Implementation Plan

**Goal:** Create a 2:45, clean, Apple-like demo video for SortSage without voiceover (relying on on-screen text).

**Architecture:** We will use the HyperFrames framework to build the video composition programmatically. The project consists of a root composition with 7 scenes, using HTML/CSS for layouts and React-like component structures for motion. Real app screen recordings (simulated/live-captured) will be integrated for the demo sections (Scenes 3 & 4).

**Tech Stack:** HyperFrames (HTML/CSS/GSAP), FFmpeg, Python (for local app orchestration).

**Spec:** `video/README.md` and `video/demo_script.txt`

## Global Constraints
- Length: 2-3 minutes (target: 2:45)
- Aspect Ratio: 16:9 (1920x1080)
- Format: MP4 (H.264)
- Style: Clean, minimalist, "Apple-like"
- Fonts: Sans-serif (bundled fonts)
- Colors: Primary #3B82F6, Secondary #10B981

## Review Focus
- **Incorrect Timing:** Does every scene match the storyboard duration exactly? (Check via `npx hyperframes check`)
- **Visual Glitches:** Are there any layout overflows? (Check via `npx hyperframes snapshot --review`)
- **Missing Interaction:** Do the chat/upload demo scenes feel real? (Manual inspection)
- **Audio:** Is the background music non-distracting? (Manual inspection)
- **Text Safety:** Is all text within 80% title-safe area? (Check via Studio guides)

---

### Task 1: Initialize HyperFrames Project

**Files:**
- Create: `video/sortsage-video/`
- Modify: `video/README.md` (Update project status)

- [ ] **Step 1: Initialize**
Run: `npx hyperframes init video/sortsage-video --skip-skills --skill=hyperframes`

- [ ] **Step 2: Commit**
Run: `git add video/sortsage-video` and `git commit -m "feat: init video project"`

### Task 2: Build Compositions (Scenes 1-7)

**Files:**
- Create: `video/sortsage-video/compositions/*.html`

**Interfaces:**
- Consumes: None
- Produces: `window.__timelines["scene-X"]` for root composition.

- [ ] **Step 1: Create scene compositions**
Implement scenes 1-7 using the storyboard logic, focusing on the "Apple-like" clean aesthetic.

- [ ] **Step 2: Verify**
Run: `npx hyperframes check`

### Task 3: Integrate App Demos (Scenes 3-4)

**Files:**
- Modify: `video/sortsage-video/compositions/scene-3.html`, `scene-4.html`

**Interfaces:**
- Consumes: Running SortSage backend/frontend
- Produces: Screen recordings embedded as assets.

- [ ] **Step 1: Record demos**
Use a local browser session (Playwright/browser) to record the app interactions (uploading an item, asking a question).

- [ ] **Step 2: Import media**
Place recorded MP4s in `video/sortsage-video/assets/`.

### Task 4: Final Assembly and Render

**Files:**
- Modify: `video/sortsage-video/index.html`

- [ ] **Step 1: Assemble**
Connect all scene compositions to the root `index.html`.

- [ ] **Step 2: Add Audio**
Add royalty-free "Inspiring Tech" background music.

- [ ] **Step 3: Review**
Run: `npx hyperframes snapshot --review` and inspect output.

- [ ] **Step 4: Finalize**
Render the final `sortsage-demo-2026.mp4`.
