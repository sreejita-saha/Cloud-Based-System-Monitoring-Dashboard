"""
Data model and reader for system metrics (threads, RAM, etc.).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import List

import logging
import platform

import psutil
from dataclasses_json import dataclass_json


@dataclass_json
@dataclass
class Metric:
    name: str
    value: float


@dataclass_json
@dataclass
class Device:
    logger = logging.getLogger(__name__)

    name: str

    @staticmethod
    def read_PC_metrics() -> "DataSnapshot":
        """
        Read basic PC metrics and return them wrapped in a DataSnapshot.
        """
        pc_device_name = platform.node()
        device = Device(name=pc_device_name)
        snapshot = DataSnapshot(device=device)

        Device.logger.info("Reading data from local device %s", device.name)

        num_system_threads = 0
        num_processes = 0
        for process in psutil.process_iter(["num_threads", "name"]):
            try:
                thread_count = process.num_threads()
                Device.logger.debug(
                    "Process %s(%d) has %d threads",
                    process.name(),
                    process.pid,
                    thread_count,
                )
                num_system_threads += thread_count
                num_processes += 1
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                # Skip processes we can't access
                continue

        Device.logger.info(
            "#System Threads: %d across %d processes",
            num_system_threads,
            num_processes,
        )
        snapshot.metrics.append(Metric(name="num_system_threads", value=num_system_threads))
        snapshot.metrics.append(Metric(name="num_processes", value=num_processes))

        memory = psutil.virtual_memory()
        used_ram_mb = memory.used / (1024 * 1024)
        total_ram_mb = memory.total / (1024 * 1024)
        ram_percent = memory.percent

        Device.logger.info(
            "RAM Usage: %.2f MB / %.2f MB (%.1f%%)",
            used_ram_mb,
            total_ram_mb,
            ram_percent,
        )
        snapshot.metrics.append(Metric(name="used_ram_mb", value=used_ram_mb))
        snapshot.metrics.append(Metric(name="total_ram_mb", value=total_ram_mb))
        snapshot.metrics.append(Metric(name="ram_percent", value=ram_percent))

        return snapshot


@dataclass_json
@dataclass
class DataSnapshot:
    logger = logging.getLogger(__name__)

    device: Device | None = None
    timestamp: datetime = field(default_factory=datetime.now)
    metrics: List[Metric] = field(default_factory=list)

