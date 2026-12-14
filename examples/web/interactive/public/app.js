window.luma.ready(() => {
  const name = window.luma.state("Guest");
  const clicks = window.luma.state(0);

  window.luma.bindValue("#name", name);
  window.luma.bindText("#name-preview", name);
  window.luma.bindText("#click-count", clicks);

  window.luma.on("[data-action='increment']", "click", () => {
    clicks.update(value => value + 1);
  });
});
