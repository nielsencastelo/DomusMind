"""Leva o WSL até serviços que só escutam no próprio Windows, como o Ollama. Uso, no Windows: python ponte_wsl.py IP PORTA...

IP é o endereço do Windows na rede interna do WSL. Só ela alcança a ponte; a rede da casa não.
"""

import asyncio
import ipaddress
import sys


async def copy(reader, writer):
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except OSError:
        pass
    finally:
        writer.close()


def door(port):
    async def serve(reader, writer):
        try:
            there = await asyncio.open_connection("127.0.0.1", port)
        except OSError:
            writer.close()
            return
        await asyncio.gather(copy(reader, there[1]), copy(there[0], writer))

    return serve


async def main(ip, ports):
    if not ipaddress.ip_address(ip).is_private or ipaddress.ip_address(ip).is_unspecified:
        raise SystemExit("Use o endereço interno do WSL.")
    servers = [await asyncio.start_server(door(int(p)), ip, int(p)) for p in ports]
    await asyncio.gather(*(s.serve_forever() for s in servers))


asyncio.run(main(sys.argv[1], sys.argv[2:]))
