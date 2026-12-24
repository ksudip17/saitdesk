import { useEffect, useState } from 'react';
import { getUser, logout } from './api.js';
import BookingForm from './BookingForm.jsx';
import Login from './Login.jsx';

const App = () => {
  const [user, setUser] = useState(undefined); // undefined: checking, null: logged out

  const loadUser = () =>
    getUser()
      .then(setUser)
      .catch(() => setUser(null));

  useEffect(() => {
    loadUser();
  }, []);

  const signOut = async () => {
    await logout();
    setUser(null);
  };

  return (
    <main>
      <h1>SaitDesk booking</h1>
      {user === null && <Login onLogin={loadUser} />}
      {user && (
        <>
          <p>
            {user} <button onClick={signOut}>Log out</button>
          </p>
          <BookingForm />
        </>
      )}
    </main>
  );
};

export default App;
