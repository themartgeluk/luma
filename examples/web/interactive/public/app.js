window.luma.ready(() => {
  const name = window.luma.state("Guest");

  window.luma.bindValue("#name", name);
  const stopPreview = window.luma.render("#name-preview", name, value => "Hello, " + value + "!");

  window.luma.mount("[data-luma-component='counter']", element => {
    const clicks = window.luma.state(0);
    const stopText = window.luma.bindText("[data-count]", clicks, element);
    const stopClick = window.luma.on("[data-action='increment']", "click", () => {
      clicks.update(value => value + 1);
    }, {root: element});

    return () => {
      stopClick();
      stopText();
      clicks.destroy();
    };
  });
});
