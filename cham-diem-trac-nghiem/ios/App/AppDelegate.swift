import UIKit
import WebKit

@main
final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?

    func application(_ application: UIApplication, didFinishLaunchingWithOptions options: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        let main = UIWindow(frame: UIScreen.main.bounds)
        main.rootViewController = SheetController()
        main.makeKeyAndVisible()
        window = main
        return true
    }
}

final class SheetController: UIViewController, WKNavigationDelegate, WKUIDelegate, WKScriptMessageHandler {
    private var browser: WKWebView!
    override func viewDidLoad() {
        super.viewDidLoad()
        let config = WKWebViewConfiguration()
        config.allowsInlineMediaPlayback = true
        config.mediaTypesRequiringUserActionForPlayback = []
        config.userContentController.add(self, name: "exportBook")
        let bridge = """
        window.addEventListener('load', () => {
          document.getElementById('offline').textContent='Trên iPhone'
        })
        window.saveBook = async function() {
          if(rows.some(r=>warnings(r,key).length)&&!confirm('Còn bài cần kiểm tra. Xuất kèm cảnh báo?'))return
          let reader=new FileReader()
          reader.onload=()=>window.webkit.messageHandlers.exportBook.postMessage(reader.result.split(',')[1])
          reader.onerror=()=>alert('Không đọc được bảng điểm')
          busy('Đang nhúng ảnh phiếu vào Excel…')
          try { reader.readAsDataURL(await workbook(key, rows, currentExam().title, getPhoto)) }
          finally { progress.close() }
        }
        """
        config.userContentController.addUserScript(WKUserScript(source: bridge, injectionTime: .atDocumentEnd, forMainFrameOnly: true))
        let web = WKWebView(frame: view.bounds, configuration: config)
        web.autoresizingMask = [.flexibleWidth, .flexibleHeight]
        web.scrollView.contentInsetAdjustmentBehavior = .never
        web.uiDelegate = self
        web.navigationDelegate = self
        browser = web
        view.addSubview(web)
        guard let page = Bundle.main.url(forResource: "index", withExtension: "html", subdirectory: "Web") else {
            assertionFailure("Missing Web resources")
            return
        }
        web.loadFileURL(page, allowingReadAccessTo: page.deletingLastPathComponent())
    }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        decisionHandler(action.request.url?.isFileURL == true ? .allow : .cancel)
    }

    func webView(_ webView: WKWebView, runJavaScriptAlertPanelWithMessage message: String, initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping () -> Void) {
        let alert = UIAlertController(title: "Chấm Phiếu", message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Đóng", style: .default) { _ in completionHandler() })
        present(alert, animated: true)
    }

    func webView(_ webView: WKWebView, runJavaScriptConfirmPanelWithMessage message: String, initiatedByFrame frame: WKFrameInfo, completionHandler: @escaping (Bool) -> Void) {
        let alert = UIAlertController(title: "Chấm Phiếu", message: message, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: "Hủy", style: .cancel) { _ in completionHandler(false) })
        alert.addAction(UIAlertAction(title: "Tiếp tục", style: .default) { _ in completionHandler(true) })
        present(alert, animated: true)
    }

    func userContentController(_ controller: WKUserContentController, didReceive message: WKScriptMessage) {
        guard message.frameInfo.isMainFrame, message.name == "exportBook",
              let text = message.body as? String, let data = Data(base64Encoded: text) else { return }
        let url = FileManager.default.temporaryDirectory.appendingPathComponent("Bang-diem.xlsx")
        do {
            try data.write(to: url, options: [.atomic, .completeFileProtection])
            let sheet = UIActivityViewController(activityItems: [url], applicationActivities: nil)
            sheet.popoverPresentationController?.sourceView = view
            sheet.popoverPresentationController?.sourceRect = CGRect(x: view.bounds.midX, y: view.bounds.midY, width: 1, height: 1)
            sheet.completionWithItemsHandler = { _, _, _, _ in try? FileManager.default.removeItem(at: url) }
            present(sheet, animated: true)
        } catch {
            let alert = UIAlertController(title: "Không lưu được bảng điểm", message: error.localizedDescription, preferredStyle: .alert)
            alert.addAction(UIAlertAction(title: "Đóng", style: .default))
            present(alert, animated: true)
        }
    }
}
