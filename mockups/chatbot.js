(() => {
    const API_CHATBOT = "http://127.0.0.1:8000/chatbot/consultar";

    let estado = {};
    let ocupado = false;

    const contenedor = document.createElement("div");

    contenedor.id = "tkt-chatbot";

    contenedor.innerHTML = `
        <button id="chatbot-abrir" type="button">
            💬 Asistente TKT
        </button>

        <section id="chatbot-panel"
                 aria-label="Asistente TKT"
                 hidden>

            <header class="chatbot-header">
                <div>
                    <strong>Asistente TKT</strong>
                    <small>Encontrá tu próximo evento</small>
                </div>

                <button id="chatbot-cerrar"
                        aria-label="Cerrar asistente"
                        type="button">✕</button>
            </header>

            <div id="chatbot-mensajes"
                 role="log"
                 aria-live="polite"></div>

            <div id="chatbot-opciones"></div>

            <form id="chatbot-form">
                <input id="chatbot-input"
                       type="text"
                       maxlength="500"
                       placeholder="Escribí tu consulta..."
                       aria-label="Consulta al asistente"
                       autocomplete="off">

                <button type="submit">Enviar</button>
            </form>

            <button id="chatbot-reiniciar" type="button">
                Iniciar nueva conversación
            </button>

        </section>
    `;

    document.body.appendChild(contenedor);

    const panel = document.getElementById("chatbot-panel");
    const mensajes = document.getElementById("chatbot-mensajes");
    const opciones = document.getElementById("chatbot-opciones");
    const input = document.getElementById("chatbot-input");
    const formulario = document.getElementById("chatbot-form");

    function agregarMensaje(texto, tipo = "asistente") {
        const mensaje = document.createElement("div");

        mensaje.className = `chatbot-mensaje ${tipo}`;
        mensaje.textContent = texto;

        mensajes.appendChild(mensaje);
        mensajes.scrollTop = mensajes.scrollHeight;

        return mensaje;
    }

    function mostrarOpciones(lista, paso) {
        opciones.replaceChildren();

        lista.forEach(valor => {
            const boton = document.createElement("button");

            boton.type = "button";
            boton.textContent = valor;
            boton.className = "chatbot-opcion";

            boton.addEventListener("click", () => {
                if (ocupado) return;

                agregarMensaje(valor, "usuario");

                if (paso === "ciudad") {
                    estado.ciudad = valor;
                    delete estado.categoria;
                }

                if (paso === "categoria") {
                    estado.categoria = valor;
                }

                consultar();
            });

            opciones.appendChild(boton);
        });
    }

    function mostrarEventos(eventos) {
        if (!eventos.length) return;

        const resultados = document.createElement("div");

        resultados.className = "chatbot-resultados";

        eventos.forEach(evento => {
            const tarjeta = document.createElement("article");
            tarjeta.className = "chatbot-evento";

            if (evento.imagen) {
                try {
                    const url = new URL(
                        evento.imagen,
                        window.location.href
                    );

                    if (["http:", "https:"].includes(url.protocol)) {
                        const imagen = document.createElement("img");

                        imagen.src = url.href;
                        imagen.alt = `Afiche de ${evento.nombre}`;
                        imagen.loading = "lazy";

                        tarjeta.appendChild(imagen);
                    }
                } catch {
                    // El evento se muestra aunque no tenga imagen válida.
                }
            }

            const nombre = document.createElement("strong");
            nombre.textContent = evento.nombre;

            const ubicacion = document.createElement("p");
            ubicacion.textContent =
                `${evento.ciudad} · ${evento.lugar}`;

            const fecha = document.createElement("p");
            fecha.textContent = new Date(
                evento.fecha
            ).toLocaleString("es-AR");

            const disponibilidad = document.createElement("p");

            disponibilidad.className = "chatbot-disponibilidad";

            const cantidad = evento.entradas_disponibles;

            disponibilidad.textContent =
                cantidad === 1
                    ? "¡Última entrada!"
                    : cantidad <= 5
                    ? `¡Últimas ${cantidad} entradas!`
                    : "Entradas disponibles";

            if (cantidad <= 5) {
                disponibilidad.classList.add("chatbot-ultimas");
            }

            const enlace = document.createElement("a");

            enlace.className = "button small";
            enlace.href =
                `evento.html?id=${encodeURIComponent(evento.id)}`;

            enlace.textContent = "Ver evento y entradas";

            tarjeta.append(
                nombre,
                ubicacion,
                fecha,
                disponibilidad,
                enlace
            );

            resultados.appendChild(tarjeta);
        });

        mensajes.appendChild(resultados);
        mensajes.scrollTop = mensajes.scrollHeight;
    }

    async function consultar(mensaje = "") {
        if (ocupado) return;

        ocupado = true;

        input.disabled = true;

        formulario.querySelector("button").disabled = true;

        document.getElementById(
            "chatbot-reiniciar"
        ).disabled = true;

        const opcionesAnteriores = [...opciones.children];

        opciones.replaceChildren();

        const espera = agregarMensaje("Buscando eventos...");

        try {
            const respuesta = await fetch(API_CHATBOT, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    ...estado,
                    mensaje
                })
            });

            const datos = await respuesta.json();

            if (!respuesta.ok) {
                throw new Error(
                    typeof datos.detail === "string"
                        ? datos.detail
                        : "No pudimos completar la consulta."
                );
            }

            estado = {};

            for (const campo of ["ciudad", "categoria", "fecha"]) {
                if (datos[campo]) {
                    estado[campo] = datos[campo];
                }
            }

            espera.remove();

            agregarMensaje(datos.mensaje);

            mostrarOpciones(
                datos.opciones || [],
                datos.paso
            );

            mostrarEventos(datos.eventos || []);

        } catch (error) {
            espera.remove();

            agregarMensaje(
                error.message || "No pudimos conectar con el asistente."
            );

            opciones.append(...opcionesAnteriores);

        } finally {
            ocupado = false;
            input.disabled = false;

            formulario.querySelector("button").disabled = false;

            document.getElementById(
                "chatbot-reiniciar"
            ).disabled = false;
        }
    }

    function reiniciar() {
        if (ocupado) return;

        estado = {};

        mensajes.replaceChildren();
        opciones.replaceChildren();

        input.value = "";

        consultar();
    }

    document.getElementById(
        "chatbot-abrir"
    ).addEventListener("click", () => {
        panel.hidden = false;

        if (!mensajes.children.length) {
            reiniciar();
        }
    });

    document.getElementById(
        "chatbot-cerrar"
    ).addEventListener("click", () => {
        panel.hidden = true;
    });

    document.getElementById(
        "chatbot-reiniciar"
    ).addEventListener("click", reiniciar);

    formulario.addEventListener("submit", evento => {
        evento.preventDefault();

        const mensaje = input.value.trim();

        if (!mensaje || ocupado) return;

        agregarMensaje(mensaje, "usuario");

        input.value = "";

        consultar(mensaje);
    });
})();
