const stripTags = (html) => html.replace(/<[^>]*>/g, '');

// Frappe puts user facing errors in _server_messages: a JSON list of JSON strings.
const errorText = (body, status) => {
  if (body._server_messages) {
    return JSON.parse(body._server_messages)
      .map((item) => stripTags(JSON.parse(item).message))
      .join(' ');
  }
  return body.message ?? body.exception ?? `Request failed (${status})`;
};

const request = async (path, { params, data } = {}) => {
  const query = params ? `?${new URLSearchParams(params)}` : '';
  const response = await fetch(`${path}${query}`, {
    method: data ? 'POST' : 'GET',
    headers: { Accept: 'application/json', ...(data && { 'Content-Type': 'application/json' }) },
    body: data && JSON.stringify(data),
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(errorText(body, response.status));
  return body;
};

export const login = (usr, pwd) => request('/api/method/login', { data: { usr, pwd } });

export const logout = () => request('/api/method/logout', { data: {} });

export const getUser = async () => (await request('/api/method/frappe.auth.get_logged_user')).message;

export const getPujaTypes = async () =>
  (await request('/api/resource/Puja Type', { params: { limit_page_length: 0 } })).data;

export const getAvailablePandits = async (slot) =>
  (await request('/api/method/saitdesk.api.get_available_pandits', { params: slot })).message;

export const createBooking = async (booking) =>
  (await request('/api/method/saitdesk.api.create_booking', { data: booking })).message;
