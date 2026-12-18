// Only exchange requests with the Streamlit frame serving this component.
const analyzeOnline = (() => {
  let pending;
  const post = (type, fields) => window.parent.postMessage(
    {isStreamlitMessage:true, type:'streamlit:'+type, ...fields}, location.origin);
  const update = value => post('setComponentValue', {value, dataType:'json'});
  window.addEventListener('message', event => {
    if (event.source !== parent || event.origin !== location.origin ||
        event.data?.type !== 'streamlit:render') return;
    const reply = event.data.args?.reply;
    if (!reply || !pending || pending.id !== reply.id) return;
    clearTimeout(pending.timer);
    pending.resolve(reply.result);
    pending = null;
    update({ack:reply.id});
  });
  post('componentReady', {apiVersion:1});
  post('setFrameHeight', {height:880});
  return payload => new Promise((resolve, reject) => {
    if (pending) return reject(Error('An analysis is already running. Please try again shortly.'));
    const id = crypto.randomUUID();
    const timer = setTimeout(() => {
      pending = null;
      update({ack:id});
      reject(Error('The server took too long to respond. Refresh and retry with a smaller file.'));
    }, 300000);
    pending = {id, resolve, timer};
    update({id,...payload});
  });
})();
