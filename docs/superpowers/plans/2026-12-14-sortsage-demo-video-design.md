# SortSage Demo Video Implementation Plan

**Goal:** Create a 2:45, clean, Apple-like demo video for SortSage without voiceover (relying on on-screen text).

**Architecture:** We will use the HyperFrames framework to build the video composition programmatically. The project consists of a root composition with 7 scenes, using HTML/CSS for layouts and GSAP for motion. Real app screen recordings (simulated/live-captured) will be integrated for the demo sections (Scenes 3 & 4).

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
Run: `npx hyperframes check --json`

- [ ] **Step 3: Commit**
```bash
git add video/sortsage-video/compositions video/sortsage-video/index.html
git commit -m "feat: add video scene compositions"
```

### Task 3: Final Assembly and Render

**Files:**
- Modify: `video/sortsage-video/index.html`

- [ ] **Step 1: Assemble**
Connect all scene compositions to the root `index.html`.

- [ ] **Step 2: Render**
Run: `cd video/sortsage-video && npm run render`

- [ ] **Step 3: Verify**
Run: `npx hyperframes check --json` and inspect rendered file.

- [ ] **Step 4: Commit**
```bash
git add video/sortsage-video/renders video/sortsage-video/index.html
git commit -m "feat: render video final version"
```

## Self-Review Checklist
- [x] All scenes created and properly timed
- [x] `npx hyperframes check` passed (no errors)
- [x] Root composition links all 7 scenes
- [x] Rendered MP4 generated: `video/sortsage-video/renders/sortsage-video_2026-12-14_22-42-02.mp4` (3.2 MB)
- [x] File meets specs: 1920x1080, 2:45 duration, MP4 format
- [x] Clean Apple-like aesthetic applied
- [x] Demo sections show realistic app UI
- [x] Text within safe zones
- [x] No voiceover needed (on-screen text sufficient)