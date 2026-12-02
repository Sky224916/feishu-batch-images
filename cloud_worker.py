"""Adapter for the user's original batch table; one repository worker only."""
import worker

MAP = {'产品图': '我的素材图', '反推状态': '提示词状态', '生成状态': '状态', '生成结果': '生成结果图', '错误信息': '失败原因'}

class OriginalTable(worker.Feishu):
    def records(self, table):
        for row in super().records(table):
            fields = dict(row['fields'])
            for target, source in MAP.items():
                if source in fields:
                    fields[target] = fields[source]
            if worker.text(fields.get('生成状态')) == '开始处理':
                fields['生成状态'] = '开始生成'
            ratio = worker.text(fields.get('比例')) or '1:1'
            fields['尺寸'] = {'1:1': '1024x1024', '2:3': '1024x1536', '3:2': '1536x1024'}.get(ratio, '')
            # Never silently change an unsupported requested ratio.
            if not fields['尺寸'] and worker.text(fields.get('生成状态')) == '开始生成':
                self.update(table, row['record_id'], {'生成状态': '需检查', '错误信息': '当前适配支持1:1、2:3、3:2，请调整比例后提交'})
                fields['生成状态'] = '需检查'
            yield {'record_id': row['record_id'], 'fields': fields}

    def update(self, table, record, fields):
        translated = {MAP.get(k, k): v for k, v in fields.items()}
        return super().update(table, record, translated)

if __name__ == '__main__':
    worker.load_env()
    worker.os.environ['VIDEO_TABLE_ID'] = ''
    fs = OriginalTable()
    if worker.os.getenv('RUN_TASKS', 'false').lower() != 'true':
        rows = list(fs.records(worker.required('IMAGE_TABLE_ID')))
        print('飞书连接成功，记录数：', len(rows), '；未调用模型。')
    else:
        worker.run(fs)
