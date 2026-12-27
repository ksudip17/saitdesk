import { useEffect, useState } from 'react';
import { createBooking, getAvailablePandits, getPujaTypes } from './api.js';

const today = () => new Date().toLocaleDateString('en-CA'); // YYYY-MM-DD in local time

const emptySlot = { puja_type: '', puja_date: '', start_time: '' };

const BookingForm = () => {
  const [pujaTypes, setPujaTypes] = useState([]);
  const [slot, setSlot] = useState(emptySlot);
  const [pandits, setPandits] = useState(null); // null means: not searched yet
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [booked, setBooked] = useState('');

  useEffect(() => {
    getPujaTypes()
      .then(setPujaTypes)
      .catch((err) => setError(err.message));
  }, []);

  // A changed slot makes the earlier list of free Pandits out of date.
  const changeSlot = ({ target }) => {
    setSlot({ ...slot, [target.name]: target.value });
    setPandits(null);
    setBooked('');
  };

  const run = async (action) => {
    setBusy(true);
    setError('');
    try {
      await action();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const search = (event) => {
    event.preventDefault();
    run(async () => setPandits(await getAvailablePandits(slot)));
  };

  const book = (event) => {
    event.preventDefault();
    const details = Object.fromEntries(new FormData(event.target));
    run(async () => {
      setBooked(await createBooking({ ...slot, ...details }));
      setPandits(null);
    });
  };

  return (
    <>
      <form onSubmit={search}>
        <fieldset disabled={busy}>
          <label>
            Puja type
            <select name="puja_type" value={slot.puja_type} onChange={changeSlot} required>
              <option value="">Choose one</option>
              {pujaTypes.map(({ name }) => (
                <option key={name}>{name}</option>
              ))}
            </select>
          </label>
          <label>
            Date
            <input name="puja_date" type="date" min={today()} value={slot.puja_date} onChange={changeSlot} required />
          </label>
          <label>
            Start time
            <input name="start_time" type="time" value={slot.start_time} onChange={changeSlot} required />
          </label>
          <button>Find free Pandits</button>
        </fieldset>
      </form>

      {pandits?.length === 0 && <p>No Pandit is free at that time.</p>}

      {pandits?.length > 0 && (
        <form onSubmit={book}>
          <fieldset disabled={busy}>
            <label>
              Pandit
              <select name="pandit" required>
                {pandits.map(({ name, full_name }) => (
                  <option key={name} value={name}>
                    {full_name}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Jajman name
              <input name="jajman_name" required />
            </label>
            <label>
              Jajman phone
              <input name="jajman_phone" type="tel" required />
            </label>
            <label>
              Address
              <textarea name="address" rows="3" required />
            </label>
            <button>Book</button>
          </fieldset>
        </form>
      )}

      {error && <p className="error">{error}</p>}
      {booked && <p className="success">Booked: {booked}</p>}
    </>
  );
};

export default BookingForm;
