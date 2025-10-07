from django.shortcuts import render
from django.http import JsonResponse
import psutil
import json
from datetime import datetime
import platform

def dashboard(request):
    """Página principal do dashboard"""
    try:
        # Informações do sistema
        info_sistema = {
            'cpu_count': psutil.cpu_count(),
            'cpu_percent': round(psutil.cpu_percent(interval=1), 1),
            'memoria_total_gb': round(psutil.virtual_memory().total / (1024**3), 1),
            'memoria_usada_gb': round(psutil.virtual_memory().used / (1024**3), 1),
            'memoria_livre_gb': round(psutil.virtual_memory().available / (1024**3), 1),
            'memoria_percent': round(psutil.virtual_memory().percent, 1),
            'sistema_nome': platform.system() + ' ' + platform.release(),
            'hostname': platform.node(),
            'arquitetura': platform.machine(),
            'timestamp': datetime.now().strftime('%d/%m/%Y %H:%M:%S')
        }
        
        # Informações de disco (usando C:\ no Windows)
        try:
            if platform.system() == 'Windows':
                disk_usage = psutil.disk_usage('C:\\')
            else:
                disk_usage = psutil.disk_usage('/')
            
            info_sistema['disco_total_gb'] = round(disk_usage.total / (1024**3), 1)
            info_sistema['disco_usado_gb'] = round(disk_usage.used / (1024**3), 1)
            info_sistema['disco_livre_gb'] = round(disk_usage.free / (1024**3), 1)
            info_sistema['disco_percent'] = round((disk_usage.used / disk_usage.total) * 100, 1)
        except:
            info_sistema['disco_total_gb'] = 0
            info_sistema['disco_usado_gb'] = 0
            info_sistema['disco_livre_gb'] = 0
            info_sistema['disco_percent'] = 0
        
        # Informações de bateria (se disponível)
        try:
            bateria = psutil.sensors_battery()
            if bateria:
                info_sistema['bateria_percent'] = round(bateria.percent, 1)
                info_sistema['bateria_plugged'] = bateria.power_plugged
            else:
                info_sistema['bateria_percent'] = None
                info_sistema['bateria_plugged'] = False
        except:
            info_sistema['bateria_percent'] = None
            info_sistema['bateria_plugged'] = False
            
        # Uptime do sistema
        try:
            uptime_seconds = psutil.boot_time()
            uptime = datetime.now() - datetime.fromtimestamp(uptime_seconds)
            days = uptime.days
            hours, remainder = divmod(uptime.seconds, 3600)
            minutes, _ = divmod(remainder, 60)
            info_sistema['uptime'] = f"{days}d {hours}h {minutes}m"
        except:
            info_sistema['uptime'] = "N/A"
        
        # Top processos por CPU
        processos = []
        try:
            for processo in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'status']):
                try:
                    pinfo = processo.info
                    if pinfo['cpu_percent'] is None:
                        pinfo['cpu_percent'] = 0.0
                    if pinfo['memory_percent'] is None:
                        pinfo['memory_percent'] = 0.0
                    
                    processos.append({
                        'pid': pinfo['pid'],
                        'name': pinfo['name'] or 'N/A',
                        'cpu_percent': round(pinfo['cpu_percent'], 1),
                        'memory_percent': round(pinfo['memory_percent'], 1),
                        'status': pinfo['status']
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                    continue
        except Exception as e:
            print(f"Erro ao obter processos: {e}")
        
        # Ordenar por CPU e pegar os top 10
        processos = sorted(processos, key=lambda x: x['cpu_percent'], reverse=True)[:10]
        
        return render(request, 'monitor/dashboard.html', {
            'info_sistema': info_sistema,
            'processos': processos
        })
        
    except Exception as e:
        return render(request, 'monitor/dashboard.html', {
            'erro': f'Erro ao carregar dados do sistema: {str(e)}',
            'info_sistema': {},
            'processos': []
        })

def get_cpu_info():
    """Obtém informações da CPU"""
    return {
        'cores_fisicos': psutil.cpu_count(logical=False),
        'cores_logicos': psutil.cpu_count(logical=True),
        'uso_cpu': psutil.cpu_percent(interval=1),
        'uso_por_core': psutil.cpu_percent(interval=1, percpu=True),
        'frequencia': psutil.cpu_freq()._asdict() if psutil.cpu_freq() else None,
    }

def get_memory_info():
    """Obtém informações da memória"""
    memory = psutil.virtual_memory()
    swap = psutil.swap_memory()
    
    return {
        'memoria_total': memory.total,
        'memoria_disponivel': memory.available,
        'memoria_usada': memory.used,
        'memoria_livre': memory.free,
        'porcentagem_uso': memory.percent,
        'swap_total': swap.total,
        'swap_usada': swap.used,
        'swap_livre': swap.free,
        'swap_porcentagem': swap.percent,
    }

def get_battery_info():
    """Obtém informações da bateria"""
    try:
        battery = psutil.sensors_battery()
        if battery:
            return {
                'porcentagem': battery.percent,
                'conectado': battery.power_plugged,
                'tempo_restante': battery.secsleft if battery.secsleft != psutil.POWER_TIME_UNLIMITED else None,
            }
        else:
            return {'error': 'Bateria não encontrada'}
    except:
        return {'error': 'Informações de bateria não disponíveis'}

def get_disk_info():
    """Obtém informações dos discos"""
    discos = []
    for partition in psutil.disk_partitions():
        try:
            usage = psutil.disk_usage(partition.mountpoint)
            discos.append({
                'dispositivo': partition.device,
                'ponto_montagem': partition.mountpoint,
                'sistema_arquivos': partition.fstype,
                'total': usage.total,
                'usado': usage.used,
                'livre': usage.free,
                'porcentagem': (usage.used / usage.total) * 100,
            })
        except PermissionError:
            # Algumas partições podem não ser acessíveis
            continue
    return discos

def get_network_info():
    """Obtém informações da rede"""
    stats = psutil.net_io_counters()
    return {
        'bytes_enviados': stats.bytes_sent,
        'bytes_recebidos': stats.bytes_recv,
        'pacotes_enviados': stats.packets_sent,
        'pacotes_recebidos': stats.packets_recv,
    }

def system_info_api(request):
    """API que retorna informações gerais do sistema"""
    try:
        data = {
            'timestamp': datetime.now().isoformat(),
            'sistema': {
                'nome': platform.system(),
                'versao': platform.version(),
                'arquitetura': platform.architecture()[0],
                'processador': platform.processor(),
                'hostname': platform.node(),
            },
            'cpu': get_cpu_info(),
            'memoria': get_memory_info(),
            'bateria': get_battery_info(),
            'discos': get_disk_info(),
            'rede': get_network_info(),
            'boot_time': datetime.fromtimestamp(psutil.boot_time()).isoformat(),
        }
        return JsonResponse(data)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def processes_api(request):
    """API que retorna lista de processos"""
    try:
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'status', 'create_time']):
            try:
                pinfo = proc.info
                pinfo['create_time'] = datetime.fromtimestamp(pinfo['create_time']).isoformat()
                processes.append(pinfo)
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                pass
        
        # Ordenar por uso de CPU (decrescente)
        processes.sort(key=lambda x: x['cpu_percent'] or 0, reverse=True)
        
        return JsonResponse({'processes': processes[:50]})  # Limitar a 50 processos
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def process_detail_api(request, pid):
    """API que retorna detalhes de um processo específico"""
    try:
        proc = psutil.Process(pid)
        
        # Obter informações detalhadas
        with proc.oneshot():
            info = {
                'pid': proc.pid,
                'nome': proc.name(),
                'status': proc.status(),
                'cpu_percent': proc.cpu_percent(),
                'memory_percent': proc.memory_percent(),
                'memory_info': proc.memory_info()._asdict(),
                'create_time': datetime.fromtimestamp(proc.create_time()).isoformat(),
                'num_threads': proc.num_threads(),
                'cmdline': proc.cmdline(),
                'cwd': proc.cwd() if hasattr(proc, 'cwd') else None,
                'username': proc.username(),
            }
            
            # Tentar obter informações adicionais que podem falhar
            try:
                info['connections'] = [conn._asdict() for conn in proc.connections()]
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                info['connections'] = []
                
            try:
                info['open_files'] = [f._asdict() for f in proc.open_files()]
            except (psutil.AccessDenied, psutil.NoSuchProcess):
                info['open_files'] = []
        
        return JsonResponse(info)
    except psutil.NoSuchProcess:
        return JsonResponse({'error': 'Processo não encontrado'}, status=404)
    except psutil.AccessDenied:
        return JsonResponse({'error': 'Acesso negado ao processo'}, status=403)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)

def processos(request):
    """View para listar todos os processos"""
    try:
        processos_list = []
        for processo in psutil.process_iter(['pid', 'name', 'cpu_percent', 'memory_percent', 'status', 'username']):
            try:
                pinfo = processo.info
                if pinfo['cpu_percent'] is None:
                    pinfo['cpu_percent'] = 0.0
                if pinfo['memory_percent'] is None:
                    pinfo['memory_percent'] = 0.0
                
                # Calcular memória em MB
                try:
                    memory_info = round(processo.memory_info().rss / (1024 * 1024), 1)
                except:
                    memory_info = 0
                
                processos_list.append({
                    'pid': pinfo['pid'],
                    'name': pinfo['name'] or 'N/A',
                    'cpu_percent': round(pinfo['cpu_percent'], 1),
                    'memory_percent': round(pinfo['memory_percent'], 1),
                    'memory_info': memory_info,
                    'status': pinfo['status'],
                    'username': pinfo['username']
                })
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue
        
        # Ordenar por CPU
        processos_list = sorted(processos_list, key=lambda x: x['cpu_percent'], reverse=True)
        
        return render(request, 'monitor/processos.html', {
            'processos': processos_list
        })
        
    except Exception as e:
        return render(request, 'monitor/processos.html', {
            'erro': f'Erro ao carregar processos: {str(e)}',
            'processos': []
        })

def detalhe_processo(request, pid):
    """View para detalhes de um processo específico"""
    try:
        processo = psutil.Process(pid)
        
        # Obter informações detalhadas
        processo_info = {
            'pid': processo.pid,
            'name': processo.name(),
            'status': processo.status(),
            'cpu_percent': round(processo.cpu_percent(), 1),
            'memory_percent': round(processo.memory_percent(), 1),
            'create_time': datetime.fromtimestamp(processo.create_time()).strftime('%d/%m/%Y %H:%M:%S'),
        }
        
        # Informações opcionais que podem falhar
        try:
            processo_info['ppid'] = processo.ppid()
        except:
            processo_info['ppid'] = None
            
        try:
            processo_info['username'] = processo.username()
        except:
            processo_info['username'] = None
            
        try:
            memory_info = processo.memory_info()
            processo_info['memory_info'] = {
                'rss': round(memory_info.rss / (1024 * 1024), 1),
                'vms': round(memory_info.vms / (1024 * 1024), 1)
            }
        except:
            processo_info['memory_info'] = {'rss': 0, 'vms': 0}
            
        try:
            processo_info['num_threads'] = processo.num_threads()
        except:
            processo_info['num_threads'] = 0
            
        try:
            processo_info['cmdline'] = processo.cmdline()
        except:
            processo_info['cmdline'] = []
            
        try:
            processo_info['connections'] = processo.connections()
        except:
            processo_info['connections'] = []
        
        return render(request, 'monitor/detalhe_processo.html', {
            'processo': processo_info
        })
        
    except psutil.NoSuchProcess:
        return render(request, 'monitor/detalhe_processo.html', {
            'erro': f'Processo com PID {pid} não encontrado.',
            'processo': None
        })
    except Exception as e:
        return render(request, 'monitor/detalhe_processo.html', {
            'erro': f'Erro ao obter detalhes do processo: {str(e)}',
            'processo': None
        })
