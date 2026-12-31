//! Native backend bootstrap for the What If Pro Render addon.
//!
//! The first milestone probes the Direct2D + Direct3D 11 device path.
//! Scene drawing is deliberately kept behind the Python renderer contract
//! until the native surface and resource-lifetime layer is implemented.

use pyo3::prelude::*;

#[cfg(windows)]
fn probe_d3d11() -> Result<String, String> {
    use windows::Win32::Graphics::Direct2D::{
        D2D1CreateFactory, D2D1_FACTORY_TYPE_SINGLE_THREADED, ID2D1Factory,
    };
    use windows::Win32::Graphics::Direct3D::{
        D3D_FEATURE_LEVEL_10_0, D3D_FEATURE_LEVEL_10_1, D3D_FEATURE_LEVEL_11_0,
        D3D_DRIVER_TYPE_HARDWARE,
    };
    use windows::Win32::Foundation::HMODULE;
    use windows::Win32::Graphics::Direct3D11::{
        D3D11CreateDevice, ID3D11Device, ID3D11DeviceContext,
        D3D11_CREATE_DEVICE_BGRA_SUPPORT, D3D11_SDK_VERSION,
    };

    let levels = [
        D3D_FEATURE_LEVEL_11_0,
        D3D_FEATURE_LEVEL_10_1,
        D3D_FEATURE_LEVEL_10_0,
    ];
    let mut device: Option<ID3D11Device> = None;
    let mut context: Option<ID3D11DeviceContext> = None;
    let mut selected_level = D3D_FEATURE_LEVEL_11_0;

    unsafe {
        D3D11CreateDevice(
            None,
            D3D_DRIVER_TYPE_HARDWARE,
            HMODULE::default(),
            D3D11_CREATE_DEVICE_BGRA_SUPPORT,
            Some(&levels),
            D3D11_SDK_VERSION,
            Some(&mut device),
            Some(&mut selected_level),
            Some(&mut context),
        )
        .map_err(|error| format!("D3D11 device creation failed: {error}"))?;

        let _factory: ID2D1Factory =
            D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED, None)
                .map_err(|error| format!("Direct2D factory creation failed: {error}"))?;
    }

    let level = match selected_level {
        D3D_FEATURE_LEVEL_11_0 => "11_0",
        D3D_FEATURE_LEVEL_10_1 => "10_1",
        D3D_FEATURE_LEVEL_10_0 => "10_0",
        _ => "other",
    };
    Ok(format!("Direct2D + Direct3D 11 initialized (feature level {level})"))
}

#[cfg(not(windows))]
fn probe_d3d11() -> Result<String, String> {
    Err("Direct2D/Direct3D 11 are available only on Windows".to_owned())
}

#[pyfunction]
fn backend_info() -> (&'static str, &'static str) {
    if cfg!(windows) {
        ("windows-d2d-d3d11", "Direct2D + Direct3D 11")
    } else {
        ("cpu-fallback", "CPU fallback")
    }
}

#[pyfunction]
fn probe_hardware() -> (bool, String) {
    match probe_d3d11() {
        Ok(message) => (true, message),
        Err(error) => (false, error),
    }
}

#[pymodule]
fn _pro_render_native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(backend_info, module)?)?;
    module.add_function(wrap_pyfunction!(probe_hardware, module)?)?;
    Ok(())
}
