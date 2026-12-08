// No network in tests: a stray fetch throws, and sockets cannot connect.
import net from 'node:net';
import dgram from 'node:dgram';

globalThis.fetch = () => {
  throw new Error('network is blocked in tests');
};

const block = () => {
  throw new Error('network is blocked in tests');
};
net.Socket.prototype.connect = block;
net.connect = block;
net.createConnection = block;
dgram.createSocket = block;
