(() => {
  const nav = document.querySelector(".main-nav");
  if (!nav) return;

  const roles = new Set([
    "cliente",
    "event_owner",
    "administrador"
  ]);

  const token = localStorage.getItem("ticketera_token");
  let user = null;

  try {
    user = JSON.parse(
      localStorage.getItem("ticketera_usuario") || "null"
    );
  } catch {
    user = null;
  }

  const role = token && user && roles.has(user.rol)
    ? user.rol
    : null;

  if (!role && token) {
    localStorage.removeItem("ticketera_token");
    localStorage.removeItem("ticketera_usuario");
  }

  const destination = link => {
    try {
      return new URL(
        link.getAttribute("href"),
        location.href
      ).pathname.split("/").pop();
    } catch {
      return "";
    }
  };

  const findLink = file => (
    Array.from(nav.querySelectorAll("a"))
      .find(link => destination(link) === file)
  );

  let purchases = findLink("mis-compras.html");

  if (!purchases) {
    purchases = document.createElement("a");
    purchases.href = "mis-compras.html";
    purchases.textContent = "Mis compras";

    const events = findLink("index.html");

    nav.insertBefore(
      purchases,
      events ? events.nextSibling : nav.firstChild
    );
  }

  const authenticated = role !== null;

  const organizer =
    role === "event_owner" ||
    role === "administrador";

  const administrator = role === "administrador";
  const customer = role === "cliente";

  const organizerLink = findLink("organizador.html");
  const administrationLink = findLink("usuarios.html");
  const accountLink = findLink("acceso.html");
  let queuesLink = findLink("colas-admin.html");

  if (!queuesLink) {
    queuesLink = document.createElement("a");
    queuesLink.href = "colas-admin.html";
    queuesLink.textContent = "Colas";
    nav.insertBefore(
      queuesLink,
      administrationLink ? administrationLink.nextSibling : accountLink
    );
  }

  purchases.hidden = !customer;

  if (organizerLink) {
    organizerLink.hidden = !organizer;
  }

  if (administrationLink) {
    administrationLink.hidden = !administrator;
  }

  queuesLink.hidden = !administrator;

  if (accountLink) {
    accountLink.hidden = authenticated;
  }

  if (authenticated) {

    const identity = document.createElement("span");

    identity.className = "pill neutral";
    identity.textContent = user.nombre || user.email;

    identity.setAttribute(
      "aria-label",
      `Sesión iniciada: ${identity.textContent}`
    );

    const perfil = document.createElement("a");

    perfil.href = "perfil.html";
    perfil.className = identity.className;
    perfil.textContent = `${identity.textContent} · Mi perfil`;

    nav.appendChild(perfil);

    const logout = document.createElement("a");

    logout.href = "#";
    logout.textContent = "Cerrar sesión";

    logout.addEventListener("click", async event => {

      event.preventDefault();

      try {
        await fetch("http://127.0.0.1:8000/logout", {
          method: "POST",
          headers: {
            Authorization: `Bearer ${token}`
          }
        });
      } catch {
        // Limpiar la sesión local aunque
        // el servidor no esté disponible.
      }

      localStorage.removeItem("ticketera_token");
      localStorage.removeItem("ticketera_usuario");

      location.href = "index.html";
    });

    nav.appendChild(logout);
  }

  const currentPage = location.pathname
    .split("/")
    .pop();

  const protectedPage = (
    currentPage === "perfil.html" && !authenticated
  ) || (
    ["organizador.html", "crear-evento.html"]
      .includes(currentPage) && !organizer
  ) || (
    ["usuarios.html", "colas-admin.html"].includes(currentPage) && !administrator
  ) || (
    currentPage === "mis-compras.html" && !customer
  );

  if (protectedPage) {
    location.replace("acceso.html");
  }

})();