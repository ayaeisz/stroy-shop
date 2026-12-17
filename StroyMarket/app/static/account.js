$('#logout').onclick=async()=>{try{await api('/auth/logout','POST');location.href='/'}catch(e){toast(e.message)}};async function loadOrders(){try{const orders=await api('/orders');$('#orders').innerHTML=orders.length?orders.map(o=>`<article class="panel order"><div class="order-head"><div><b>Заказ № ${o.id}</b><div class="muted small">${new Date(o.created_at+'Z').toLocaleString('ru-RU')}</div></div><span class="status">${esc(o.status)}</span></div>${o.items.map(i=>`<div class="order-line"><span>${esc(i.name)} × ${i.quantity} ${esc(i.unit)}</span><b>${money(i.price*i.quantity)}</b></div>`).join('')}<p class="muted small">${esc(o.recipient)} · ${esc(o.phone)} · ${esc(o.address)}</p><div class="order-total">${money(o.total)}</div></article>`).join(''):'<div class="panel empty"><h2>Заказов пока нет</h2><a class="btn" href="/catalog">Перейти в каталог</a></div>';const id=new URLSearchParams(location.search).get('order');if(id&&orders.some(o=>o.id===Number(id)))toast('Заказ № '+id+' успешно оформлен')}catch(e){$('#orders').textContent=e.message}}loadOrders();


$('#password-form').addEventListener('submit', async e => {
    e.preventDefault();
    const form = e.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    const error = $('#password-error');
    error.textContent = '';
    const data = Object.fromEntries(new FormData(form));
    if (data.new_password !== data.confirm_password) {
        error.textContent = 'Новые пароли не совпадают';
        return;
    }
    if (data.new_password === data.current_password) {
        error.textContent = 'Новый пароль должен отличаться от текущего';
        return;
    }
    if (new TextEncoder().encode(data.new_password).length > 72) {
        error.textContent = 'Пароль не должен превышать 72 байта';
        return;
    }
    button.disabled = true;
    try {
        await api('/auth/change-password', 'POST', data);
        form.reset();
        location.replace('/login?password_changed=1');
    } catch (err) {
        error.textContent = err.message;
    } finally {
        button.disabled = false;
    }
});
