#!/usr/bin/env python3
"""
Scaling utility for PDF Generation Service
Allows dynamic scaling of Celery workers based on queue length and system load
"""

import os
import sys
import time
import subprocess
import argparse
from typing import Dict, Any
import redis
import json


class PDFServiceScaler:
    """Service for scaling PDF generation workers"""
    
    def __init__(self, redis_url: str = None):
        self.redis_url = redis_url or os.getenv('REDIS_URL', 'redis://localhost:6379/0')
        self.redis_client = redis.from_url(self.redis_url)
        
        # Scaling thresholds
        self.scale_up_threshold = 10    # Scale up if queue length > 10
        self.scale_down_threshold = 2   # Scale down if queue length < 2
        self.min_workers = 1           # Minimum number of workers
        self.max_workers = 10          # Maximum number of workers
        
    def get_queue_length(self, queue_name: str = 'pdf_generation') -> int:
        """Get current queue length"""
        try:
            return self.redis_client.llen(queue_name)
        except Exception as e:
            print(f"Error getting queue length: {e}")
            return 0
    
    def get_active_workers(self) -> int:
        """Get number of active workers from Docker Compose"""
        try:
            result = subprocess.run([
                'docker-compose', 'ps', '--services', '--filter', 'status=running'
            ], capture_output=True, text=True)
            
            services = result.stdout.strip().split('\n')
            worker_services = [s for s in services if 'celery-worker' in s]
            return len(worker_services)
        except Exception as e:
            print(f"Error getting active workers: {e}")
            return 0
    
    def scale_workers(self, target_count: int, service_name: str = 'celery-worker'):
        """Scale workers to target count"""
        try:
            print(f"Scaling {service_name} to {target_count} replicas...")
            subprocess.run([
                'docker-compose', 'up', '--scale', f'{service_name}={target_count}', '-d'
            ], check=True)
            print(f"Successfully scaled {service_name} to {target_count} replicas")
            return True
        except subprocess.CalledProcessError as e:
            print(f"Error scaling workers: {e}")
            return False
    
    def get_worker_stats(self) -> Dict[str, Any]:
        """Get worker statistics from Celery"""
        try:
            result = subprocess.run([
                'celery', '-A', 'tasks.celery_app', 'inspect', 'stats'
            ], capture_output=True, text=True)
            
            if result.returncode == 0:
                return json.loads(result.stdout)
            else:
                return {}
        except Exception as e:
            print(f"Error getting worker stats: {e}")
            return {}
    
    def auto_scale(self):
        """Automatically scale workers based on queue length"""
        queue_length = self.get_queue_length()
        current_workers = self.get_active_workers()
        
        print(f"Queue length: {queue_length}, Current workers: {current_workers}")
        
        # Determine target worker count
        target_workers = current_workers
        
        if queue_length > self.scale_up_threshold and current_workers < self.max_workers:
            # Scale up
            target_workers = min(current_workers + 2, self.max_workers)
            print(f"Queue overloaded, scaling up to {target_workers} workers")
            
        elif queue_length < self.scale_down_threshold and current_workers > self.min_workers:
            # Scale down
            target_workers = max(current_workers - 1, self.min_workers)
            print(f"Queue underutilized, scaling down to {target_workers} workers")
        
        # Apply scaling if needed
        if target_workers != current_workers:
            return self.scale_workers(target_workers)
        else:
            print("No scaling needed")
            return True
    
    def monitor_and_scale(self, interval: int = 60):
        """Continuously monitor and scale workers"""
        print(f"Starting auto-scaling monitor (interval: {interval}s)")
        
        while True:
            try:
                self.auto_scale()
                time.sleep(interval)
            except KeyboardInterrupt:
                print("Stopping auto-scaling monitor")
                break
            except Exception as e:
                print(f"Error in auto-scaling: {e}")
                time.sleep(interval)


def main():
    parser = argparse.ArgumentParser(description='PDF Service Scaling Utility')
    parser.add_argument('--action', choices=['scale', 'monitor', 'status'], 
                       default='status', help='Action to perform')
    parser.add_argument('--workers', type=int, help='Number of workers to scale to')
    parser.add_argument('--service', default='celery-worker', 
                       help='Service name to scale')
    parser.add_argument('--interval', type=int, default=60, 
                       help='Monitoring interval in seconds')
    parser.add_argument('--redis-url', help='Redis URL')
    
    args = parser.parse_args()
    
    scaler = PDFServiceScaler(args.redis_url)
    
    if args.action == 'scale':
        if args.workers is None:
            print("Error: --workers required for scale action")
            sys.exit(1)
        scaler.scale_workers(args.workers, args.service)
        
    elif args.action == 'monitor':
        scaler.monitor_and_scale(args.interval)
        
    elif args.action == 'status':
        queue_length = scaler.get_queue_length()
        active_workers = scaler.get_active_workers()
        worker_stats = scaler.get_worker_stats()
        
        print(f"Queue Length: {queue_length}")
        print(f"Active Workers: {active_workers}")
        print(f"Worker Stats: {json.dumps(worker_stats, indent=2)}")


if __name__ == '__main__':
    main()
