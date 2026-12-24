import { useState } from 'react';
import { login } from './api.js';

const Login = ({ onLogin }) => {
  const [error, setError] = useState('');

  const submit = async (event) => {
    event.preventDefault();
    const { usr, pwd } = Object.fromEntries(new FormData(event.target));
    try {
      await login(usr, pwd);
      await onLogin();
    } catch (err) {
      setError(err.message);
    }
  };

  return (
    <form onSubmit={submit}>
      <label>
        Email or username
        <input name="usr" autoComplete="username" required />
      </label>
      <label>
        Password
        <input name="pwd" type="password" autoComplete="current-password" required />
      </label>
      <button>Log in</button>
      {error && <p className="error">{error}</p>}
    </form>
  );
};

export default Login;
