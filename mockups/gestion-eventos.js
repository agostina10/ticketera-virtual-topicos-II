(() => {
const API='http://127.0.0.1:8000', token=()=>localStorage.getItem('ticketera_token');
const $=id=>document.getElementById(id);
async function req(path,method='GET',body){const headers={Authorization:`Bearer ${token()}`};if(body && !(body instanceof FormData)){headers['Content-Type']='application/json';body=JSON.stringify(body);}const r=await fetch(API+path,{method,headers,body,cache:'no-store'});const d=await r.json().catch(()=>null);if(!r.ok)throw Error(typeof d?.detail==='string'?d.detail:JSON.stringify(d?.detail||r.status));return d;}
window.editarEvento=function(e,recargar){const dialog=$('editor-evento');const form=$('form-editor');for(const k of ['nombre','descripcion','lugar','ciudad','categoria'])form.elements[k].value=e[k]||'';form.elements.fecha.value=(e.fecha||'').slice(0,16);form.elements.imagen.value='';$('editor-mensaje').textContent='';dialog.showModal();form.onsubmit=async ev=>{ev.preventDefault();const b=form.querySelector('[type=submit]');b.disabled=true;try{const datos={};for(const k of ['nombre','descripcion','lugar','ciudad','categoria','fecha'])datos[k]=form.elements[k].value;const file=form.elements.imagen.files[0];if(file){const fd=new FormData();fd.append('archivo',file);datos.imagen=(await req('/imagenes','POST',fd)).ruta;}await req('/eventos/'+e.id,'PATCH',datos);dialog.close();await recargar();}catch(err){$('editor-mensaje').textContent=err.message;}finally{b.disabled=false;}};};
window.botonEliminarEvento = (e, recargar, mensaje) => {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "button secondary";
  b.textContent = "Eliminar";

  b.onclick = async () => {
    if (!confirm(
      "Eliminar el evento " + e.nombre +
      "? Solo se permite si no registra compras. Esta accion es irreversible."
    )) return;

    b.disabled = true;

    try {
      await req("/eventos/" + e.id, "DELETE");
      mensaje.textContent = "Evento eliminado correctamente.";
      await recargar();
    } catch (err) {
      mensaje.textContent = err.message;
    } finally {
      b.disabled = false;
    }
  };

  return b;
};

window.botonCancelarEvento = (e, recargar, mensaje) => {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "button secondary";
  b.textContent = e.estado === "cancelando"
    ? "Reintentar cancelacion"
    : "Cancelar evento";

  b.onclick = async () => {
    if (!confirm(
      "Cancelar el evento " + e.nombre +
      "? Se bloquearan las ventas y se acreditaran los importes abonados a los clientes."
    )) return;

    b.disabled = true;
    mensaje.textContent = "Procesando cancelacion...";

    try {
      await req("/eventos/" + e.id + "/cancelacion", "POST");
      mensaje.textContent = "Evento cancelado. Reintegros procesados.";
      await recargar();

      if (typeof window.cargarDevolucionesAdmin === "function") {
        await window.cargarDevolucionesAdmin();
      }
    } catch (err) {
      mensaje.textContent = err.message;
      await recargar();
    } finally {
      b.disabled = false;
    }
  };

  return b;
};

window.cargarEventosAdmin=async()=>{const lista=$('lista-eventos-admin');try{const d=await req('/administrador/eventos');lista.replaceChildren();for(const e of d.eventos){const tr=lista.insertRow();tr.insertCell().textContent=e.nombre;tr.insertCell().textContent=e.estado;const celda=tr.insertCell();if(e.estado==='borrador'){const b=document.createElement('button');b.className='button secondary';b.textContent='Editar';b.onclick=()=>editarEvento(e,cargarEventosAdmin);celda.append(b);}if (["borrador","publicado"].includes(e.estado)) {
      celda.append(botonEliminarEvento(
        e,cargarEventosAdmin,$('eventos-admin-mensaje')
      ));
    }
    if (["publicado","cancelando"].includes(e.estado)) {
      celda.append(botonCancelarEvento(
        e,cargarEventosAdmin,$('eventos-admin-mensaje')
      ));
    }
    if (e.estado === "cancelado") {
      celda.textContent = "Evento cancelado";
    }}}catch(err){$('eventos-admin-mensaje').textContent=err.message;}};
if($('lista-eventos-admin'))cargarEventosAdmin();
})();