# Install and verify ZeroGravity

[Project](../README.md) · [Guides](README.md) · [Troubleshooting](experiments.md#troubleshooting)

Start here for a new Windows installation. If you already have Isaac Sim 6.2.0 in a Python environment, go to the [runtime check](#check-the-runtime-before-loading-a-scene) and [select the interpreter](#select-the-interpreter).

## Get the project

Download [zerogravity-v0.1.1.zip](https://github.com/ZERO-ran-Ge/zerogravity/releases/download/v0.1.1/zerogravity-v0.1.1.zip) for this release. For ongoing development, clone the repository or download the [main branch ZIP](https://github.com/ZERO-ran-Ge/zerogravity/archive/refs/heads/main.zip). Extract the whole project, including the launchers, configs, robot manifest and Python files. Preserve their relative paths.

## Runtime requirements

This setup guide targets **Windows 11 x86-64, the desktop GUI and the Python wheel distribution**. Other platforms have not been validated for this project. The only physics backend is NVIDIA PhysX. Isaac Sim 6.2.0 uses the Python package version **6.2.0.0**.

### Hardware and operating system

The following baseline comes from [NVIDIA's Isaac Sim 6.2.0 system requirements](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/requirements.html). It is a sizing guide for the simulator. The number of robots and cameras that can run in real time still needs scene-level testing.

| Component | Baseline for the Windows setup |
| --- | --- |
| OS and display | Windows 11, 64-bit, interactive desktop with an active RTX GPU |
| Processor | At least 4 cores, 7th-generation Intel Core i7 or AMD Ryzen 5 class |
| Memory | 32 GB RAM minimum. Plan for 64 GB for larger scenes. |
| Graphics | GeForce RTX 4080 class with 16 GB VRAM and hardware ray tracing. GPUs without RT cores are unsupported. |
| NVIDIA driver | NVIDIA lists 595.97 as a tested Windows driver. Use a compatible driver for your GPU and check it below. |
| Storage | 50 GB SSD baseline. Allow extra space for package downloads, caches, robot assets and CSV exports. |
| Network | HTTPS for Python wheels, initial robot assets and any uncached extensions or online assets. |

### Software and assets

| Dependency | Version or purpose |
| --- | --- |
| CPython | 3.12.x, 64-bit, in a dedicated virtual environment |
| PyTorch | 2.11.0, CUDA 13.0 wheel (cu130) for this setup |
| Isaac Sim | `isaacsim[all,extscache]==6.2.0.0` |
| Runtime packages | Kit, the GUI, OpenUSD, PhysX and extension caches come from the Isaac Sim installation. The project reads the B601-RS URDF directly. Keep its dependency pins. The kernel requires urllib3==2.7.0. |
| Scene settings and output | JSON and CSV via the Python standard library. NumPy and the USD Python bindings are supplied by the Isaac Sim environment. No ROS setup is required. |
| B601-RS | [Pinned URDF and mesh source](robot-source.md). Keep the original relative paths. The repository does not bundle robot files. |

Use a short working path. Enable Windows long path support before installing the simulator. The full NVIDIA bundle can resolve optional packages for other backends. This project uses PhysX exclusively. Do not add another simulator or a separate physics environment.

### Prepare a clean environment

Install 64-bit Python 3.12 with the Windows Python launcher. In PowerShell, start in the parent directory of the extracted project. This creates **zg620** alongside the folder that contains **Start-Lab.cmd**. The commands use the environment's interpreter directly, so activation is optional. Follow [NVIDIA's 6.2.0 Python installation guide](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/install_python.html) for the distribution terms and package details.

```powershell
nvidia-smi
py -3.12 -m venv zg620
.\zg620\Scripts\python.exe -m pip install --upgrade pip
.\zg620\Scripts\python.exe -m pip install "torch==2.11.0" --index-url https://download.pytorch.org/whl/cu130
.\zg620\Scripts\python.exe -m pip install "isaacsim[all,extscache]==6.2.0.0" "urllib3==2.7.0" --extra-index-url https://pypi.nvidia.com
```

After installation, run the checks below from this same parent directory. To launch the lab, open the extracted project folder and double-click **Start-Lab.cmd**.

The installation uses PyPI, NVIDIA's package index and the PyTorch wheel server. The robot loader needs access to raw.githubusercontent.com or a local copy of the RS directory. The default NVIDIA asset service uses omniverse-content-production.s3-us-west-2.amazonaws.com. The first launch can take longer while extensions and shaders are cached.

### Check the runtime before loading a scene

```powershell
.\zg620\Scripts\python.exe -m pip check
.\zg620\Scripts\python.exe -c "import sys, torch, importlib.metadata as md; print(sys.version, md.version('isaacsim'), torch.__version__, torch.cuda.is_available())"
.\zg620\Scripts\isaacsim.exe isaacsim.exp.compatibility_check
```

Expect no broken package requirements, Python 3.12, Isaac Sim 6.2.0.0, PyTorch 2.11.0+cu130 and CUDA availability True. Run the first launch interactively so you can review the NVIDIA license prompt. An unattended run in a new environment can stop before startup if the license has not been accepted. Check the GPU, driver, memory and operating system in the [compatibility checker](https://docs.isaacsim.omniverse.nvidia.com/6.2.0/installation/install_workstation.html). A successful CUDA check alone does not test rendering.

If the kernel reports an urllib3 mismatch, reinstall the pinned dependency **inside the dedicated environment** and repeat the checks. For a missing GPU, verify the NVIDIA driver and the CUDA wheel before proceeding.

### Select the interpreter

Open PowerShell **inside the extracted project folder**. Both launchers call [Start.cmd](../Start.cmd). It checks ZG_PYTHON first, then the active virtual environment, then a sibling zg620 environment and finally Python on PATH. To select the sibling environment explicitly, run

```powershell
$env:ZG_PYTHON = (Resolve-Path "..\zg620\Scripts\python.exe").Path
.\Start-Lab.cmd --help
```

On the first robot launch, ZeroGravity verifies or retrieves 33 robot description and mesh files (about 66 MB). See the [local asset options](robot-source.md#robot-assets) for an offline machine. Shader compilation can also delay the first view.

### Verify the lab

From the extracted project folder, run the two commands below. The first records a two-sphere collision without retrieving a robot. The second runs the simulator regression checks, including grasping, base motion, reset behavior and CSV export. Both require the same GPU and runtime as the desktop app.

```powershell
.\Start-Lab.cmd --no-robot --config configs/collision.json --headless --seconds 3
.\Start-Lab.cmd --test
```

Look for **Saved** after the first run and **PASS** after the second. Test details are in **checks.json** under the timestamped checks folder in your output directory.

Next, [choose a launcher](experiments.md#choose-a-launcher) and try a repeatable catch.
