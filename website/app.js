(() => {
  const repo = "themartgeluk/luma";
  const releasesUrl = `https://api.github.com/repos/${repo}/releases/latest`;
  const assetsUrl = `https://github.com/${repo}/releases/latest/download/`;
  const setText = (id, value) => { const el = document.getElementById(id); if (el) el.textContent = value; };
  const platforms = [
    { key: "windows", match: name => /Windows-X64-setup\.exe$/i.test(name), label: "Windows x64 installer (.exe)" },
    { key: "macos", match: name => /macOS-ARM64\.pkg$/i.test(name), label: "macOS Apple Silicon installer (.pkg)" },
    { key: "linux", match: name => /Linux-X64\.tar\.gz$/i.test(name), label: "Linux x64 archive (.tar.gz)" }
  ];
  async function loadRelease() {
    try {
      const response = await fetch(releasesUrl, { headers: { Accept: "application/vnd.github+json" } });
      if (response.status === 404) throw new Error("No stable release has been published yet.");
      if (!response.ok) throw new Error("GitHub release information is temporarily unavailable.");
      const release = await response.json();
      const version = release.tag_name || release.name || "Latest";
      setText("hero-version", version);
      setText("release-version", version);
      const notes = document.getElementById("release-notes");
      if (notes) notes.href = release.html_url;
      const assets = release.assets || [];
      let available = 0;
      for (const platform of platforms) {
        const asset = assets.find(item => platform.match(item.name));
        const button = document.getElementById(`${platform.key}-download`);
        const label = document.getElementById(`${platform.key}-package`);
        const checksum = assets.find(item => asset && item.name === `${asset.name}.sha256`);
        if (asset) {
          available++;
          if (label) label.textContent = asset.name;
          if (button) { button.href = asset.browser_download_url; button.textContent = "Download installer →"; button.classList.add("is-ready"); }
          if (checksum) {
            const link = document.getElementById(`${platform.key}-checksum`);
            if (link) { link.href = checksum.browser_download_url; link.hidden = false; }
          }
        } else if (label) {
          label.textContent = "Not included in this release";
        }
      }
      const status = document.getElementById("release-status");
      if (status) status.innerHTML = `<strong>${available ? "Official release found" : "No platform packages found"}</strong><span>${available} of 3 platform installers are attached to ${escapeHtml(version)}. See <a href="${escapeHtml(release.html_url)}" target="_blank" rel="noreferrer">the release page</a> for every asset.</span>`;
    } catch (error) {
      setText("hero-version", "Preview build");
      setText("release-version", "No stable release yet");
      for (const platform of platforms) {
        setText(`${platform.key}-package`, "Not published yet");
        const button = document.getElementById(`${platform.key}-download`);
        if (button) { button.textContent = "View project status →"; button.href = `https://github.com/${repo}/releases`; }
      }
      const status = document.getElementById("release-status");
      if (status) status.innerHTML = `<strong>Preview stage</strong><span>${escapeHtml(error.message)} Installers will appear here automatically after an official version is published. Builds and development progress are available on <a href="https://github.com/${repo}" target="_blank" rel="noreferrer">GitHub</a>.</span>`;
    }
  }
  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, char => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[char]));
  }
  const toggle = document.querySelector(".menu-toggle");
  const nav = document.querySelector(".main-nav");
  if (toggle && nav) toggle.addEventListener("click", () => {
    const open = toggle.getAttribute("aria-expanded") !== "true";
    toggle.setAttribute("aria-expanded", String(open));
    nav.classList.toggle("nav-open", open);
  });
  loadRelease();
})();