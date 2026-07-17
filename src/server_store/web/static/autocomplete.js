/* Lightweight autocomplete dropdown that doesn't rely on native <datalist>
 * rendering (which is unreliable across real-world browser setups - it can
 * silently fail to show suggestions in some Chromium builds while working
 * fine in Firefox on the exact same markup). Renders its own popup so
 * behavior is consistent everywhere.
 *
 * Usage:
 *   attachAutocomplete(inputEl, () => ['Dell', 'HP', ...])
 *   attachAutocomplete(inputEl, 'some-datalist-id')  // reads <option> values from that <datalist>
 *
 * The second argument can be a function (called fresh on every keystroke,
 * so it can return different options depending on other page state) or a
 * string id of a <datalist> element to read options from.
 */
function attachAutocomplete(input, source) {
  const getOptions = typeof source === "function"
    ? source
    : () => [...document.getElementById(source).options].map((o) => o.value);

  input.setAttribute("autocomplete", "off");
  input.removeAttribute("list");

  const wrapper = input.parentElement;
  if (getComputedStyle(wrapper).position === "static") {
    wrapper.style.position = "relative";
  }

  const box = document.createElement("div");
  box.className = "ac-suggestions";
  box.hidden = true;
  wrapper.appendChild(box);

  let activeIndex = -1;

  function currentItems() {
    return [...box.querySelectorAll(".ac-suggestion")];
  }

  function setActive(index) {
    const items = currentItems();
    items.forEach((el, i) => el.classList.toggle("active", i === index));
    if (items[index]) items[index].scrollIntoView({ block: "nearest" });
    activeIndex = index;
  }

  function select(value) {
    input.value = value;
    // Dispatch first so other listeners (e.g. known-spec lookups) see the
    // new value, then hide() last - our own "input" listener below will
    // have just re-shown the box via render(), so hide() must run after.
    input.dispatchEvent(new Event("change", { bubbles: true }));
    input.dispatchEvent(new Event("input", { bubbles: true }));
    hide();
  }

  function hide() {
    box.hidden = true;
    activeIndex = -1;
  }

  function render() {
    const query = input.value.trim().toLowerCase();
    const all = getOptions() || [];
    const matches = (query ? all.filter((v) => v.toLowerCase().includes(query)) : all).slice(0, 25);

    box.innerHTML = "";
    if (!matches.length) {
      hide();
      return;
    }
    for (const value of matches) {
      const item = document.createElement("div");
      item.className = "ac-suggestion";
      item.textContent = value;
      item.addEventListener("mousedown", (e) => {
        e.preventDefault();
        select(value);
      });
      box.appendChild(item);
    }
    box.hidden = false;
    activeIndex = -1;
  }

  input.addEventListener("input", render);
  input.addEventListener("focus", render);
  input.addEventListener("blur", () => setTimeout(hide, 150));
  input.addEventListener("keydown", (e) => {
    if (box.hidden) return;
    const items = currentItems();
    if (e.key === "ArrowDown") {
      e.preventDefault();
      setActive(Math.min(activeIndex + 1, items.length - 1));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      setActive(Math.max(activeIndex - 1, 0));
    } else if (e.key === "Enter") {
      if (activeIndex >= 0 && items[activeIndex]) {
        e.preventDefault();
        select(items[activeIndex].textContent);
      }
    } else if (e.key === "Escape") {
      hide();
    }
  });
}
