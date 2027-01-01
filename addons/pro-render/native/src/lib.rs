//! Native Direct2D renderer backed by a Direct3D 11 device.
//!
//! The public first-version API renders simple vector primitives into RGBA8
//! frames. Scene-session integration remains in Python so projects keep their
//! existing scene format and CPU fallback.

use pyo3::prelude::*;

#[cfg(windows)]
mod windows_renderer {
    use std::collections::HashMap;
    use std::mem::ManuallyDrop;
    use windows::core::Interface;
    use windows::Win32::Foundation::{HMODULE, RPC_E_CHANGED_MODE};
    use windows::Win32::Graphics::Direct2D::Common::{
        D2D1_ALPHA_MODE_PREMULTIPLIED, D2D1_COLOR_F, D2D1_PIXEL_FORMAT, D2D_POINT_2U,
        D2D_RECT_F, D2D_SIZE_U,
    };
    use windows::Win32::Graphics::Direct2D::{
        D2D1CreateFactory, ID2D1DeviceContext, ID2D1Factory1, ID2D1RenderTarget,
        D2D1_BITMAP_OPTIONS_TARGET, D2D1_BITMAP_PROPERTIES1, D2D1_DEVICE_CONTEXT_OPTIONS_NONE,
        D2D1_ELLIPSE, D2D1_FACTORY_TYPE_SINGLE_THREADED, D2D1_BITMAP_OPTIONS_CPU_READ,
        D2D1_BITMAP_OPTIONS_CANNOT_DRAW, D2D1_MAP_OPTIONS_READ,
    };
    use windows::Win32::Graphics::Direct3D::{
        D3D_DRIVER_TYPE_HARDWARE, D3D_FEATURE_LEVEL_10_0, D3D_FEATURE_LEVEL_10_1,
        D3D_FEATURE_LEVEL_11_0,
    };
    use windows::Win32::Graphics::Direct3D11::{
        D3D11CreateDevice, ID3D11Device, D3D11_CREATE_DEVICE_BGRA_SUPPORT, D3D11_SDK_VERSION,
    };
    use windows::Win32::Graphics::Dxgi::{Common::DXGI_FORMAT_B8G8R8A8_UNORM, IDXGIDevice};
    use windows::Win32::Graphics::Imaging::{
        CLSID_WICImagingFactory, GUID_WICPixelFormat32bppPBGRA, IWICImagingFactory,
        WICBitmapCacheOnLoad, WICRect,
    };
    use windows::Win32::System::Com::{
        CoCreateInstance, CoInitializeEx, CoUninitialize, CLSCTX_INPROC_SERVER,
        COINIT_APARTMENTTHREADED,
    };
    use windows_numerics::Vector2;

    struct ComApartment {
        owned: bool,
    }
    impl Drop for ComApartment {
        fn drop(&mut self) {
            if self.owned {
                unsafe { CoUninitialize() }
            }
        }
    }

    fn create_device() -> windows::core::Result<(ID3D11Device, &'static str)> {
        let levels = [
            D3D_FEATURE_LEVEL_11_0,
            D3D_FEATURE_LEVEL_10_1,
            D3D_FEATURE_LEVEL_10_0,
        ];
        let mut device: Option<ID3D11Device> = None;
        let mut selected = D3D_FEATURE_LEVEL_11_0;
        unsafe {
            D3D11CreateDevice(
                None,
                D3D_DRIVER_TYPE_HARDWARE,
                HMODULE::default(),
                D3D11_CREATE_DEVICE_BGRA_SUPPORT,
                Some(&levels),
                D3D11_SDK_VERSION,
                Some(&mut device),
                Some(&mut selected),
                None,
            )?;
        }
        let level = match selected {
            D3D_FEATURE_LEVEL_11_0 => "11_0",
            D3D_FEATURE_LEVEL_10_1 => "10_1",
            D3D_FEATURE_LEVEL_10_0 => "10_0",
            _ => "other",
        };
        Ok((
            device.expect("D3D11 returned success without a device"),
            level,
        ))
    }

    pub fn render(
        width: u32,
        height: u32,
        commands: &[(u8, f32, f32, f32, f32, u8, u8, u8, u8)],
    ) -> windows::core::Result<(Vec<u8>, &'static str)> {
        let com = unsafe { CoInitializeEx(None, COINIT_APARTMENTTHREADED) };
        if com.is_err() && com != RPC_E_CHANGED_MODE {
            return Err(windows::core::Error::from(com));
        }
        let _apartment = ComApartment { owned: com.is_ok() };

        let (d3d, feature_level) = create_device()?;
        let dxgi: IDXGIDevice = d3d.cast()?;
        let factory: ID2D1Factory1 =
            unsafe { D2D1CreateFactory(D2D1_FACTORY_TYPE_SINGLE_THREADED, None)? };
        let d2d_device = unsafe { factory.CreateDevice(&dxgi)? };
        let context: ID2D1DeviceContext =
            unsafe { d2d_device.CreateDeviceContext(D2D1_DEVICE_CONTEXT_OPTIONS_NONE)? };
        let render_target: ID2D1RenderTarget = context.cast()?;

        let wic: IWICImagingFactory =
            unsafe { CoCreateInstance(&CLSID_WICImagingFactory, None, CLSCTX_INPROC_SERVER)? };
        let bitmap = unsafe {
            wic.CreateBitmap(
                width,
                height,
                &GUID_WICPixelFormat32bppPBGRA,
                WICBitmapCacheOnLoad,
            )?
        };

        let bitmap_properties = D2D1_BITMAP_PROPERTIES1 {
            pixelFormat: D2D1_PIXEL_FORMAT {
                format: DXGI_FORMAT_B8G8R8A8_UNORM,
                alphaMode: D2D1_ALPHA_MODE_PREMULTIPLIED,
            },
            dpiX: 96.0,
            dpiY: 96.0,
            bitmapOptions: D2D1_BITMAP_OPTIONS_TARGET,
            colorContext: ManuallyDrop::new(None),
        };
        let target =
            unsafe { context.CreateBitmapFromWicBitmap(&bitmap, Some(&bitmap_properties))? };
        let readback_properties = D2D1_BITMAP_PROPERTIES1 {
            pixelFormat: D2D1_PIXEL_FORMAT {
                format: DXGI_FORMAT_B8G8R8A8_UNORM,
                alphaMode: D2D1_ALPHA_MODE_PREMULTIPLIED,
            },
            dpiX: 96.0,
            dpiY: 96.0,
            bitmapOptions: D2D1_BITMAP_OPTIONS_CPU_READ | D2D1_BITMAP_OPTIONS_CANNOT_DRAW,
            colorContext: ManuallyDrop::new(None),
        };
        let readback = unsafe {
            context.CreateBitmap(
                D2D_SIZE_U { width, height },
                None,
                0,
                &readback_properties,
            )?
        };
        unsafe {
            context.SetTarget(&target);
            context.BeginDraw();
            context.Clear(Some(&D2D1_COLOR_F {
                r: 0.0,
                g: 0.0,
                b: 0.0,
                a: 0.0,
            }));
        }

        let mut brushes = HashMap::new();
        for &(kind, x, y, w, h, red, green, blue, alpha) in commands {
            let color = D2D1_COLOR_F {
                r: red as f32 / 255.0,
                g: green as f32 / 255.0,
                b: blue as f32 / 255.0,
                a: alpha as f32 / 255.0,
            };
            let key = (red, green, blue, alpha);
            if !brushes.contains_key(&key) {
                let brush = unsafe { render_target.CreateSolidColorBrush(&color, None)? };
                brushes.insert(key, brush);
            }
            let brush = brushes.get(&key).expect("brush inserted");
            match kind {
                0 => {
                    let rect = D2D_RECT_F {
                        left: x,
                        top: y,
                        right: x + w,
                        bottom: y + h,
                    };
                    unsafe { context.FillRectangle(&rect, brush) };
                }
                1 => {
                    let ellipse = D2D1_ELLIPSE {
                        point: Vector2 {
                            X: x + w * 0.5,
                            Y: y + h * 0.5,
                        },
                        radiusX: w * 0.5,
                        radiusY: h * 0.5,
                    };
                    unsafe { context.FillEllipse(&ellipse, brush) };
                }
                2 => {
                    unsafe {
                        context.DrawLine(
                            Vector2 { X: x, Y: y },
                            Vector2 { X: x + w, Y: y },
                            brush,
                            h.max(1.0),
                            None,
                        )
                    };
                }
                _ => continue,
            }
        }
        unsafe {
            context.EndDraw(None, None)?;
        }

        // The WIC source bitmap is only used to initialize the D2D target.
        // Copy the rendered D2D target into a CPU-readable bitmap before mapping;
        // reading the original WIC source would return the untouched transparent image.
        let stride = width.checked_mul(4).expect("validated width");
        let mut bgra = vec![0u8; (stride * height) as usize];
        unsafe {
            readback.CopyFromBitmap(
                Some(&D2D_POINT_2U { x: 0, y: 0 }),
                &target,
                None,
            )?;
            let mapped = readback.Map(D2D1_MAP_OPTIONS_READ)?;
            for row in 0..height {
                let source = mapped.bits.add((row * mapped.pitch) as usize);
                let destination = bgra.as_mut_ptr().add((row * stride) as usize);
                std::ptr::copy_nonoverlapping(source, destination, stride as usize);
            }
            readback.Unmap()?;
        }

        // WIC returns premultiplied BGRA; the Python API promises straight RGBA.
        let mut rgba = vec![0u8; bgra.len()];
        for (src, dst) in bgra.chunks_exact(4).zip(rgba.chunks_exact_mut(4)) {
            let a = src[3] as u32;
            dst[3] = src[3];
            if a == 0 {
                dst[0] = 0;
                dst[1] = 0;
                dst[2] = 0;
            } else {
                dst[0] = ((src[2] as u32 * 255 + a / 2) / a).min(255) as u8;
                dst[1] = ((src[1] as u32 * 255 + a / 2) / a).min(255) as u8;
                dst[2] = ((src[0] as u32 * 255 + a / 2) / a).min(255) as u8;
            }
        }
        Ok((rgba, feature_level))
    }
}

#[pyfunction]
fn backend_info() -> (&'static str, &'static str) {
    if cfg!(windows) {
        (
            "windows-d2d-d3d11",
            "Direct2D device context on Direct3D 11",
        )
    } else {
        ("cpu-fallback", "Python CPU renderer")
    }
}

#[pyfunction]
fn probe_hardware() -> (bool, String) {
    #[cfg(windows)]
    {
        match windows_renderer::render(1, 1, &[]) {
            Ok((_, level)) => (
                true,
                format!("Direct2D + Direct3D 11 ready (feature level {level})"),
            ),
            Err(error) => (
                false,
                format!("Direct2D/Direct3D 11 initialization failed: {error}"),
            ),
        }
    }
    #[cfg(not(windows))]
    {
        (
            false,
            "Direct2D/Direct3D 11 are available only on Windows".to_owned(),
        )
    }
}

#[pyfunction]
fn render_rgba(
    width: u32,
    height: u32,
    commands: Vec<(u8, f32, f32, f32, f32, u8, u8, u8, u8)>,
) -> PyResult<(Vec<u8>, String)> {
    if width == 0
        || height == 0
        || width > 8192
        || height > 8192
        || (width as u64) * (height as u64) > 33_554_432
    {
        return Err(pyo3::exceptions::PyValueError::new_err(
            "frame dimensions exceed renderer limits",
        ));
    }
    if commands.len() > 10_000 {
        return Err(pyo3::exceptions::PyValueError::new_err(
            "too many drawing commands",
        ));
    }
    for (kind, x, y, w, h, _, _, _, _) in &commands {
        if *kind > 2 || ![x, y, w, h].iter().all(|v| v.is_finite()) || *w < 0.0 || *h < 0.0 {
            return Err(pyo3::exceptions::PyValueError::new_err(
                "invalid drawing command",
            ));
        }
    }
    #[cfg(windows)]
    {
        let (pixels, level) = windows_renderer::render(width, height, &commands)
            .map_err(|error| pyo3::exceptions::PyRuntimeError::new_err(error.to_string()))?;
        Ok((pixels, format!("direct2d-d3d11:{level}")))
    }
    #[cfg(not(windows))]
    {
        let _ = commands;
        Err(pyo3::exceptions::PyRuntimeError::new_err(
            "native Direct2D rendering is available only on Windows; use the Python CPU fallback",
        ))
    }
}

#[pymodule]
fn _pro_render_native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(backend_info, module)?)?;
    module.add_function(wrap_pyfunction!(probe_hardware, module)?)?;
    module.add_function(wrap_pyfunction!(render_rgba, module)?)?;
    Ok(())
}
